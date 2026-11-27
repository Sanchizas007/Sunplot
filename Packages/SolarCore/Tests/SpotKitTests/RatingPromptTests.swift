import Foundation
import Testing
@testable import SpotKit

/// Nobody is asked for a rating too early, in a screenshot run, or twice by the same version.
struct RatingPromptTests {

    private func ask(_ memory: RatingPrompt.Memory,
                     skyline: Bool = true,
                     version: String = "1.4",
                     firstRun: Bool = false,
                     automated: Bool = false) -> Bool {
        RatingPrompt.shouldAsk(memory, hasMeasuredSkyline: skyline, version: version,
                               isFirstRun: firstRun, isAutomatedRun: automated)
    }

    @Test("Opening the app several times in one day counts as one day")
    func oneDayIsOneDay() {
        var memory = RatingPrompt.Memory()
        for _ in 0..<10 { memory = memory.opened(on: "2026-11-27") }
        #expect(memory.daysOpened == 1)
        memory = memory.opened(on: "2026-11-28")
        #expect(memory.daysOpened == 2)
    }

    @Test("Not before the app has been opened on three different days")
    func notTooEarly() {
        let two = RatingPrompt.Memory(daysOpened: 2, lastDay: "2026-11-28")
        let three = RatingPrompt.Memory(daysOpened: 3, lastDay: "2026-11-29")
        #expect(!ask(two))
        #expect(ask(three))
    }

    @Test("Not before a skyline has been traced")
    func needsASkyline() {
        let memory = RatingPrompt.Memory(daysOpened: 5, lastDay: "2026-12-01")
        #expect(!ask(memory, skyline: false))
        #expect(ask(memory, skyline: true))
    }

    @Test("Not on a first launch, and not in a screenshot or test run")
    func quietWhenItShouldBe() {
        let memory = RatingPrompt.Memory(daysOpened: 5, lastDay: "2026-12-01")
        #expect(!ask(memory, firstRun: true))
        #expect(!ask(memory, automated: true))
    }

    @Test("Once per version: asked in 1.4, not again in 1.4, but again in 1.5")
    func oncePerVersion() {
        let memory = RatingPrompt.Memory(daysOpened: 5, lastDay: "2026-12-01").asked(in: "1.4")
        #expect(!ask(memory, version: "1.4"))
        #expect(ask(memory, version: "1.5"))
    }

    @Test("The day is the person's own calendar day, zero-padded")
    func dayKeyUsesTheCalendar() {
        // 30 Nov 23:30 in UTC is already 1 Dec 12:30 in Auckland.
        let date = Date(timeIntervalSince1970: 1_796_081_400)
        var utc = Calendar(identifier: .gregorian)
        utc.timeZone = TimeZone(identifier: "UTC")!
        var auckland = Calendar(identifier: .gregorian)
        auckland.timeZone = TimeZone(identifier: "Pacific/Auckland")!
        #expect(RatingPrompt.dayKey(for: date, calendar: utc) == "2026-11-30")
        #expect(RatingPrompt.dayKey(for: date, calendar: auckland) == "2026-12-01")
    }
}
