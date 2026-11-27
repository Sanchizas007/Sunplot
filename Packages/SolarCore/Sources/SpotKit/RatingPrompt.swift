import Foundation

/// When the app may ask for a rating in the App Store.
///
/// A garden app with no rating at all looks like one nobody has tried, and the people who have
/// tried it are happy to say so, if they are asked once, at a good moment. The good moment here
/// is a person who has come back on several different days and has traced at least one skyline:
/// they have been through the part of the app that does the work, and the answer it gave them
/// was their own garden's. Nobody is asked on a first launch, in the middle of the tour, or from
/// a screenshot run, and nobody is asked twice by the same version of the app.
///
/// iOS decides in the end: it shows the prompt at most three times in a year and may show
/// nothing at all. This only decides whether to ask it.
public enum RatingPrompt {

    /// Different calendar days the app has to have been opened on before anyone is asked.
    public static let daysNeeded = 3

    /// What is remembered between launches. Plain values, so that a test can walk through a
    /// month of launches without a clock or a phone.
    public struct Memory: Equatable, Sendable {
        public var daysOpened: Int
        public var lastDay: String?
        public var askedInVersion: String?

        public init(daysOpened: Int = 0, lastDay: String? = nil, askedInVersion: String? = nil) {
            self.daysOpened = daysOpened
            self.lastDay = lastDay
            self.askedInVersion = askedInVersion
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
    }

    /// Whether to ask now.
    public static func shouldAsk(
        _ memory: Memory,
        hasMeasuredSkyline: Bool,
        version: String,
        isFirstRun: Bool,
        isAutomatedRun: Bool
    ) -> Bool {
        guard !isFirstRun, !isAutomatedRun, hasMeasuredSkyline else { return false }
        guard memory.daysOpened >= daysNeeded else { return false }
        return memory.askedInVersion != version
    }

    /// `yyyy-MM-dd` in the person's own calendar, so that "another day" means what they think
    /// it means and not what UTC does at midnight somewhere else.
    public static func dayKey(for date: Date, calendar: Calendar = .current) -> String {
        let parts = calendar.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}
