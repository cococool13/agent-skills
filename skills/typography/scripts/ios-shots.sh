#!/bin/bash
# Render SwiftUI screens at the default and largest text sizes in one simulator launch.
# ios-shots.sh OUT_DIR 'HomeView()' 'SettingsView()' -- Sources/*.swift
# For plain Swift files with no @main and no package imports. Writes OUT_DIR/ios.png.
set -euo pipefail
out=$1; shift; screens=()
while [ "$1" != -- ]; do screens+=("$1"); shift; done; shift
mkdir -p "$out"; out=$(cd "$out" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
app="$work/TypeShots.app"; mkdir "$app"
{
cat <<'S'
import SwiftUI
@main final class TypeShots: UIResponder, UIApplicationDelegate {
    func application(_ a: UIApplication, configurationForConnecting s: UISceneSession, options: UIScene.ConnectionOptions) -> UISceneConfiguration {
        let c = UISceneConfiguration(name: nil, sessionRole: s.role); c.delegateClass = TypeShotsScene.self; return c
    }
}
final class TypeShotsScene: NSObject, UIWindowSceneDelegate {
    var window: UIWindow?
    func scene(_ scene: UIScene, willConnectTo session: UISceneSession, options: UIScene.ConnectionOptions) {
        let w = UIWindow(windowScene: scene as! UIWindowScene); window = w; w.rootViewController = UIViewController(); w.makeKeyAndVisible()
        Task { @MainActor in
            var shots: [UIImage] = []
            for size in [UIContentSizeCategory.large, .accessibilityExtraExtraExtraLarge] {
                for view in screens {
                    let host = UIHostingController(rootView: view); host.traitOverrides.preferredContentSizeCategory = size
                    w.rootViewController = host
                    try? await Task.sleep(for: .milliseconds(350))
                    shots.append(UIGraphicsImageRenderer(bounds: w.bounds).image { _ in w.drawHierarchy(in: w.bounds, afterScreenUpdates: true) })
                }
            }
            let n = screens.count, b = w.bounds.size, f = UIGraphicsImageRendererFormat(); f.scale = 1
            let sheet = UIGraphicsImageRenderer(size: CGSize(width: CGFloat(n) * (b.width + 16), height: 2 * (b.height + 16)), format: f).pngData { _ in
                for (i, s) in shots.enumerated() { s.draw(in: CGRect(x: CGFloat(i % n) * (b.width + 16), y: CGFloat(i / n) * (b.height + 16), width: b.width, height: b.height)) }
            }
            try! sheet.write(to: URL.documentsDirectory.appending(path: "ios.png")); exit(0)
        }
    }
}
S
echo '@MainActor let screens: [AnyView] = ['
for s in "${screens[@]}"; do echo "AnyView($s),"; done
echo ']'
} > "$work/TypeShots.swift"
cat > "$app/Info.plist" <<'P'
<plist version="1.0"><dict><key>CFBundleIdentifier</key><string>dev.typeshots</string><key>CFBundleExecutable</key><string>TypeShots</string><key>CFBundlePackageType</key><string>APPL</string><key>UILaunchScreen</key><dict/><key>UIApplicationSceneManifest</key><dict><key>UIApplicationSupportsMultipleScenes</key><false/></dict></dict></plist>
P
sdk=$(xcrun --sdk iphonesimulator --show-sdk-version)
xcrun --sdk iphonesimulator swiftc -swift-version 5 -target "arm64-apple-ios$sdk-simulator" -parse-as-library -o "$app/TypeShots" "$work/TypeShots.swift" "$@"
codesign -s - "$app" 2>/dev/null
cat > "$work/run" <<'R'
xcrun simctl install "$SIM_UDID" "$1"
xcrun simctl launch --console-pty "$SIM_UDID" dev.typeshots >/dev/null
cp "$(xcrun simctl get_app_container "$SIM_UDID" dev.typeshots data)/Documents/ios.png" "$2/"
xcrun simctl uninstall "$SIM_UDID" dev.typeshots
R
~/.agents/skills/sim-pool/sim-pool run -- bash "$work/run" "$app" "$out"
echo "Look at: $out/ios.png (top row default size, bottom row largest)"
