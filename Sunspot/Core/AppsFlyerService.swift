import AppsFlyerLib
import Foundation
import RevenueCat
import SpotKit

/// Counting installs and app launches against the ads that are run for Sunplot.
///
/// The linked package is the **Strict** build of the SDK, the one with no code that can read the
/// advertising identifier: the binary has no AdSupport and no AppTrackingTransparency, the app
/// never shows the tracking prompt, and attribution is only what Apple allows without one,
/// SKAdNetwork and the Apple Ads token. The AppsFlyer ID is handed to RevenueCat, so that the
/// purchases RevenueCat sees are forwarded to AppsFlyer from RevenueCat's server and the app
/// carries no purchase-event code of its own.
///
/// Nothing about a spot, a location or a skyline is ever passed to it. A build with no
/// `AF_DEV_KEY` starts nothing and sends nothing, and neither does a test run or a screenshot
/// run, which are the app being exercised and not used.
///
/// What goes out is what the privacy manifest, the App Privacy answers and the privacy policy on
/// the site say it is. If this is ever taken out, take it out of all four places.
///
/// Like `PurchaseTracker` this file spells out `RevenueCat.Purchases`, because the app has a
/// type of the same name and that is the one the rest of the code means.
@MainActor
enum AppsFlyerService {
    /// The App Store ID, without the "id".
    private static let appStoreID = "6808525914"
    private static var started = false

    private static var devKey: String? {
        let value = (Bundle.main.object(forInfoDictionaryKey: "AFDevKey") as? String)?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        return PurchaseReporting.isAppsFlyerKey(value) ? value : nil
    }

    private static var isAutomatedRun: Bool {
        Demo.isRunning || PurchaseReporting.isTestRun
    }

    /// Safe to call as often as the app comes to the front: the SDK is initialised once.
    static func start() {
        guard !isAutomatedRun, let devKey else { return }
        let appsFlyer = AppsFlyerLib.shared()
        if !started {
            // In the Strict build the properties are read-only; `initialize` is the way in.
            appsFlyer.initialize(devKey: devKey, appId: appStoreID)
            #if DEBUG
            appsFlyer.isDebug = true
            #endif
            started = true
        }
        appsFlyer.start()
        if RevenueCat.Purchases.isConfigured {
            RevenueCat.Purchases.shared.attribution.setAppsflyerID(appsFlyer.getAppsFlyerUID())
        }
    }
}
