import Foundation
import Testing
@testable import SpotKit

/// Nobody is asked for a rating too early, in a screenshot run, or twice by the same version,
/// and a person who used the app once, well, is not made to wait for days that will not come.
struct RatingPromptTests {

    private func ask(_ memory: RatingPrompt.Memory,
                     skyline: Bool = false,
                     version: String = "1.5",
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

    @Test("Many days of opening the app, and nothing good that happened in it, is not a reason to ask")
    func daysAloneAreNotEnough() {
        let memory = RatingPrompt.Memory(daysOpened: 30, lastDay: "2027-01-30")
        #expect(!ask(memory))
    }

    @Test("One good moment is enough once the app has been opened on a second day")
    func oneMomentAndASecondDay() {
        let first = RatingPrompt.Memory(daysOpened: 1, lastDay: "2026-12-28", moments: 1)
        let second = first.opened(on: "2027-03-02")
        #expect(!ask(first))
        #expect(ask(second))
    }

    @Test("Two good moments are enough on the first day")
    func twoMomentsOnTheFirstDay() {
        let memory = RatingPrompt.Memory(daysOpened: 1, lastDay: "2026-12-28")
            .hadAGoodMoment().hadAGoodMoment()
        #expect(ask(memory))
    }

    @Test("Somebody who traced a skyline before moments were counted has one")
    func anOldSkylineIsAMoment() {
        let memory = RatingPrompt.Memory(daysOpened: 2, lastDay: "2026-12-30")
        #expect(!ask(memory, skyline: false))
        #expect(ask(memory, skyline: true))
    }

    @Test("Not on a first launch, and not in a screenshot or test run")
    func quietWhenItShouldBe() {
        let memory = RatingPrompt.Memory(daysOpened: 5, lastDay: "2026-12-30", moments: 5)
        #expect(!ask(memory, firstRun: true))
        #expect(!ask(memory, automated: true))
    }

    @Test("Once per version: asked in 1.5, not again in 1.5, but again in 1.6")
    func oncePerVersion() {
        let memory = RatingPrompt.Memory(daysOpened: 5, lastDay: "2026-12-30", moments: 3).asked(in: "1.5")
        #expect(!ask(memory, version: "1.5"))
        #expect(ask(memory, version: "1.6"))
    }

    @Test("Good moments are counted, and the count stops at a hundred")
    func momentsAreCapped() {
        var memory = RatingPrompt.Memory()
        for _ in 0..<250 { memory = memory.hadAGoodMoment() }
        #expect(memory.moments == 100)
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
