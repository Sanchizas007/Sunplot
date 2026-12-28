import Foundation
import Observation
import SpotKit

/// What the app has to remember for `RatingPrompt`: the days it was opened on, the good things
/// that happened in it, and the version it last asked in. Kept in the standard defaults, on the
/// phone, and read by nothing else.
@MainActor
@Observable
final class RatingPrompter {

    /// A thing that went well for the person, said once it has happened.
    enum Moment: Hashable {
        /// A skyline was traced and saved: the answer on screen is now their own garden's.
        case skylineSaved
        /// The purchase was made, or found already made on this Apple Account.
        case unlocked
        /// The year view opened for somebody who has it.
        case yearOpened
    }

    private(set) var memory: RatingPrompt.Memory
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        memory = RatingPrompt.Memory(
            daysOpened: defaults.integer(forKey: Key.days),
            lastDay: defaults.string(forKey: Key.lastDay),
            askedInVersion: defaults.string(forKey: Key.askedVersion),
            moments: defaults.integer(forKey: Key.moments)
        )
    }

    /// The app has come to the front.
    func appOpened() {
        memory = memory.opened(on: RatingPrompt.dayKey(for: .now))
        save()
    }

    /// Something good has just happened. Counted once per kind per launch of the app, so that
    /// opening the year view ten times does not look like ten reasons to ask.
    func record(_ moment: Moment) {
        guard !seenThisLaunch.contains(moment) else { return }
        seenThisLaunch.insert(moment)
        // Owning it is a thing that happened once, not at every launch of the app.
        if moment == .unlocked {
            guard !defaults.bool(forKey: Key.countedUnlock) else { return }
            defaults.set(true, forKey: Key.countedUnlock)
        }
        memory = memory.hadAGoodMoment()
        save()
    }

    /// The prompt has been requested for `version`.
    func asked(in version: String) {
        memory = memory.asked(in: version)
        save()
    }

    @ObservationIgnored private var seenThisLaunch: Set<Moment> = []

    private enum Key {
        static let days = "ratingDaysOpened"
        static let lastDay = "ratingLastDay"
        static let askedVersion = "ratingAskedVersion"
        static let moments = "ratingMoments"
        static let countedUnlock = "ratingCountedUnlock"
    }

    private func save() {
        defaults.set(memory.daysOpened, forKey: Key.days)
        defaults.set(memory.lastDay, forKey: Key.lastDay)
        defaults.set(memory.askedInVersion, forKey: Key.askedVersion)
        defaults.set(memory.moments, forKey: Key.moments)
    }
}

