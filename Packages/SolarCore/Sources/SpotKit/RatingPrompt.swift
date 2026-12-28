import Foundation

/// When the app may ask for a rating in the App Store.
///
/// A garden app with no rating at all looks like one nobody has tried, and the people who have
/// tried it are happy to say so, if they are asked once, at a good moment. This is a seasonal
/// tool: somebody traces a skyline on a Saturday, reads the answer, and may not open the app
/// again until the spring. A rule that waits for several days of use waits for people who do not
/// exist, so the question is tied to what they just got out of it, not to how long they have
/// been around.
///
/// Three things count as a good moment: a skyline traced and saved (the answer is now their own
/// garden's), the purchase made, and the year view opened. One of them, plus a second day of
/// opening the app, is enough; two of them is enough on the first day. Nobody is asked on a
/// first launch, in the middle of the tour, or from a screenshot run, and nobody is asked twice
/// by the same version of the app.
///
/// iOS decides in the end: it shows the prompt at most three times in a year and may show
/// nothing at all. This only decides whether to ask it.
public enum RatingPrompt {

    /// Different calendar days the app has to have been opened on, once there has been one good moment.
    public static let daysNeeded = 2

    /// Good moments that make a second day unnecessary.
    public static let momentsNeeded = 2

    /// What is remembered between launches. Plain values, so that a test can walk through a
    /// month of launches without a clock or a phone.
    public struct Memory: Equatable, Sendable {
        public var daysOpened: Int
        public var lastDay: String?
        public var askedInVersion: String?
        public var moments: Int

        public init(daysOpened: Int = 0, lastDay: String? = nil, askedInVersion: String? = nil, moments: Int = 0) {
            self.daysOpened = daysOpened
            self.lastDay = lastDay
            self.askedInVersion = askedInVersion
            self.moments = moments
        }

        /// The memory after the app has been brought to the front on `day` (`yyyy-MM-dd`).
        /// Opening it ten times in an afternoon counts as one day.
        public func opened(on day: String) -> Memory {
            guard day != lastDay else { return self }
            var copy = self
            copy.daysOpened += 1
            copy.lastDay = day
            return copy
        }

        /// The memory after the person has been asked in `version`.
        public func asked(in version: String) -> Memory {
            var copy = self
            copy.askedInVersion = version
            return copy
        }

        /// The memory after one more good moment. Capped: a number nobody will ever need to
        /// tell from a hundred is not worth keeping exact.
        public func hadAGoodMoment() -> Memory {
            var copy = self
            copy.moments = min(copy.moments + 1, 100)
            return copy
        }
    }

    /// Whether to ask now. `hasMeasuredSkyline` is there for people who traced a skyline before
    /// the moments were counted: it stands in for the first one.
    public static func shouldAsk(
        _ memory: Memory,
        hasMeasuredSkyline: Bool,
        version: String,
        isFirstRun: Bool,
        isAutomatedRun: Bool
    ) -> Bool {
        guard !isFirstRun, !isAutomatedRun else { return false }
        guard memory.askedInVersion != version else { return false }
        let moments = max(memory.moments, hasMeasuredSkyline ? 1 : 0)
        guard moments >= 1 else { return false }
        return moments >= momentsNeeded || memory.daysOpened >= daysNeeded
    }

    /// `yyyy-MM-dd` in the person's own calendar, so that "another day" means what they think
    /// it means and not what UTC does at midnight somewhere else.
    public static func dayKey(for date: Date, calendar: Calendar = .current) -> String {
        let parts = calendar.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}
