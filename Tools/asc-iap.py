#!/usr/bin/env python3
"""The one-time purchase of Sunplot, through the App Store Connect API: its names and
descriptions in every store locale, and its price.

  ASC_KEY_ID=… ASC_ISSUER_ID=… python3 Tools/asc-iap.py [--price 7.99]

Names and descriptions (name up to 30 characters, description up to 45) are added for every
locale that has none. The first one added to an approved purchase opens a new version of the
purchase (`PREPARE_FOR_SUBMISSION`) that the other locales join; the approved version keeps
selling meanwhile. That new version goes to App Review together with the next app version.

The price is set for the United States and Apple equalises every other territory from it. It
applies at once and only to people who buy from then on: whoever bought before has it for good.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "Tools"))
import asc  # noqa: E402

PURCHASE = "6808614422"  # app.sunplot.full

# (name, description) per App Store locale. en-US and de-DE were there from the start.
TEXTS = {
    "es-ES": ("Sunplot Completo", "Todo el año, todos los puntos, avisos, widget"),
    "es-MX": ("Sunplot Completo", "Todo el año, todos los puntos, avisos, widget"),
    "fr-FR": ("Sunplot Complet", "Toute l'année, tous les endroits, alertes"),
    "it": ("Sunplot Completo", "Tutto l'anno, tutti i punti, avvisi, widget"),
    "ja": ("Sunplot フル版", "1年分の表示、場所の追加、通知、ウィジェット"),
    "ko": ("Sunplot 전체 버전", "1년 전체, 모든 자리, 알림, 위젯"),
    "nl-NL": ("Sunplot Volledig", "Hele jaar, alle plekken, meldingen, widget"),
    "pl": ("Sunplot Pełna wersja", "Cały rok, wszystkie miejsca, alerty, widżet"),
    "pt-BR": ("Sunplot Completo", "O ano todo, todos os pontos, avisos, widget"),
    "ru": ("Sunplot Полная версия", "Весь год, все точки, уведомления, виджет"),
    "tr": ("Sunplot Tam Sürüm", "Tüm yıl, tüm noktalar, uyarılar, widget"),
    "zh-Hans": ("Sunplot 完整版", "全年视图、不限地点、提醒、小组件"),
    "zh-Hant": ("Sunplot 完整版", "全年檢視、不限地點、提醒、小工具"),
    "uk": ("Sunplot Повна версія", "Увесь рік, усі точки, сповіщення, віджет"),
    "sv": ("Sunplot Fullversion", "Hela året, alla platser, påminnelser, widget"),
    "da": ("Sunplot Fuld version", "Hele året, alle steder, påmindelser, widget"),
    "no": ("Sunplot Fullversjon", "Hele året, alle steder, varsler, widget"),
    "fi": ("Sunplot Täysi versio", "Koko vuosi, kaikki paikat, muistutukset"),
    "cs": ("Sunplot Plná verze", "Celý rok, všechna místa, upozornění, widget"),
    "sk": ("Sunplot Plná verzia", "Celý rok, všetky miesta, upozornenia, widget"),
    "hu": ("Sunplot Teljes verzió", "Az egész év, minden hely, értesítések"),
    "ro": ("Sunplot Versiunea completă", "Tot anul, toate locurile, alerte, widget"),
    "el": ("Sunplot Πλήρης έκδοση", "Όλο το έτος, όλα τα σημεία, ειδοποιήσεις"),
    "id": ("Sunplot Versi Lengkap", "Setahun penuh, semua titik, pengingat, widget"),
}


def localizations():
    existing, _ = asc.get_all(f"/v2/inAppPurchases/{PURCHASE}/inAppPurchaseLocalizations")
    have = {item["attributes"]["locale"] for item in existing}
    for locale, (name, description) in TEXTS.items():
        assert len(name) <= 30 and len(description) <= 45, locale
        if locale in have:
            continue
        print(f"  {locale}: {name}", flush=True)
        asc.request("POST", "/v1/inAppPurchaseLocalizations", {"data": {
            "type": "inAppPurchaseLocalizations",
            "attributes": {"name": name, "locale": locale, "description": description},
            "relationships": {"inAppPurchaseV2": {"data": {"type": "inAppPurchases", "id": PURCHASE}}}}})


def price(wanted):
    points, _ = asc.get_all(f"/v2/inAppPurchases/{PURCHASE}/pricePoints",
                            params={"filter[territory]": "USA", "limit": 200})
    match = [p for p in points if p["attributes"]["customerPrice"] == wanted]
    if len(match) != 1:
        sys.exit(f"no single US price point at {wanted}")
    print(f"  price: ${wanted} in the US, other territories equalised by Apple", flush=True)
    asc.request("POST", "/v1/inAppPurchasePriceSchedules", {
        "data": {"type": "inAppPurchasePriceSchedules",
                 "relationships": {"inAppPurchase": {"data": {"type": "inAppPurchases", "id": PURCHASE}},
                                   "baseTerritory": {"data": {"type": "territories", "id": "USA"}},
                                   "manualPrices": {"data": [{"type": "inAppPurchasePrices", "id": "${usa}"}]}}},
        "included": [{"type": "inAppPurchasePrices", "id": "${usa}", "attributes": {"startDate": None},
                      "relationships": {"inAppPurchasePricePoint": {
                          "data": {"type": "inAppPurchasePricePoints", "id": match[0]["id"]}}}}]})


if __name__ == "__main__":
    try:
        localizations()
        if "--price" in sys.argv:
            price(sys.argv[sys.argv.index("--price") + 1])
    except asc.APIError as error:
        sys.exit(str(error))
