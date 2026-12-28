#!/usr/bin/env python3
"""Creates (or completes) the in-app event of Sunplot as a DRAFT in App Store Connect.

    ASC_KEY_ID=… ASC_ISSUER_ID=… python3 Tools/asc-event.py create [store/event-spring-2027.json]
    ASC_KEY_ID=… ASC_ISSUER_ID=… python3 Tools/asc-event.py own-pictures      # swap in the per-language pictures
    ASC_KEY_ID=… ASC_ISSUER_ID=… python3 Tools/asc-event.py status

A draft event is not in review and not on the store: Apple looks at it only when it is added to a
review submission, which this script never does. A rerun finds the event by its reference name and
fills in whatever is missing (locales, the two pictures), so it is safe to repeat.

The file holds the dates, the badge and the texts for every language; the pictures are
build/preview/event-card-1920x1080.png and event-details-1920x1080.png (Tools/video/event_art.py).
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import asc  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = "6808525914"
PICTURES = {"EVENT_CARD": ROOT / "build/preview/event-card-1920x1080.png",
            "EVENT_DETAILS_PAGE": ROOT / "build/preview/event-details-1920x1080.png"}
# Pictures with the words in a locale's own language (Tools/video/event_art_locales.py) win over the English ones.
LOCAL = {"EVENT_CARD": "card", "EVENT_DETAILS_PAGE": "details"}


def picture_for(locale, kind):
    own = ROOT / f"build/preview/event-art/{locale}-{LOCAL[kind]}.png"
    return own if own.exists() else PICTURES[kind]


def territories():
    items, _ = asc.get_all("/v1/territories", {"limit": 200})
    return [item["id"] for item in items]


def find_event(reference):
    items, _ = asc.get_all(f"/v1/apps/{APP}/appEvents", {"limit": 50})
    for item in items:
        if item["attributes"]["referenceName"] == reference:
            return item
    return None


def stamp(day, hour):
    return f"{day}T{hour}:00Z"


def create_event(spec):
    attributes = {
        "referenceName": spec["referenceName"], "badge": spec["badge"], "deepLink": spec["deepLink"],
        "purchaseRequirement": spec["purchaseRequirement"], "priority": spec["priority"],
        "purpose": spec["purpose"],
        "territorySchedules": [{"territories": territories(),
                                "publishStart": stamp(spec["publishStart"], "08:00"),
                                "eventStart": stamp(spec["eventStart"], "06:00"),
                                "eventEnd": stamp(spec["eventEnd"], "21:00")}],
    }
    body = {"data": {"type": "appEvents", "attributes": attributes,
                     "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}}
    return asc.request("POST", "/v1/appEvents", body)["data"]


def localizations(event_id):
    items, _ = asc.get_all(f"/v1/appEvents/{event_id}/localizations", {"limit": 50})
    return {item["attributes"]["locale"]: item for item in items}


def add_localization(event_id, locale, texts):
    body = {"data": {"type": "appEventLocalizations",
                     "attributes": {"locale": locale, "name": texts["name"],
                                    "shortDescription": texts["shortDescription"],
                                    "longDescription": texts["longDescription"]},
                     "relationships": {"appEvent": {"data": {"type": "appEvents", "id": event_id}}}}}
    return asc.request("POST", "/v1/appEventLocalizations", body)["data"]


def add_picture(loc_id, kind, path):
    content = path.read_bytes()
    reservation = asc.request("POST", "/v1/appEventScreenshots", {
        "data": {"type": "appEventScreenshots",
                 "attributes": {"appEventAssetType": kind, "fileName": path.name, "fileSize": len(content)},
                 "relationships": {"appEventLocalization": {
                     "data": {"type": "appEventLocalizations", "id": loc_id}}}}})
    asc.upload_asset(reservation, path)
    asc.request("PATCH", f"/v1/appEventScreenshots/{reservation['data']['id']}", {
        "data": {"type": "appEventScreenshots", "id": reservation["data"]["id"],
                 "attributes": {"uploaded": True}}})


def pictures_of(loc_id):
    items, _ = asc.get_all(f"/v1/appEventLocalizations/{loc_id}/appEventScreenshots")
    return {item["attributes"]["appEventAssetType"]: item for item in items}


def create(path):
    spec = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    for kind, picture in PICTURES.items():
        if not picture.exists():
            sys.exit(f"missing {picture}")
    event = find_event(spec["referenceName"])
    if event is None:
        event = create_event(spec)
        print(f"event created: {event['id']} ({event['attributes'].get('eventState')})")
    else:
        print(f"event found: {event['id']} ({event['attributes'].get('eventState')})")
    have = localizations(event["id"])
    for locale, texts in spec["localizations"].items():
        loc = have.get(locale) or add_localization(event["id"], locale, texts)
        pictures = pictures_of(loc["id"])
        for kind in PICTURES:
            picture = picture_for(locale, kind)
            current = pictures.get(kind)
            if current is not None:
                state = (current["attributes"].get("assetDeliveryState") or {}).get("state")
                if state not in ("AWAITING_UPLOAD", "FAILED"):
                    continue
                # A reservation that never got its upload committed: start that picture over.
                asc.request("DELETE", f"/v1/appEventScreenshots/{current['id']}")
            add_picture(loc["id"], kind, picture)
        print(f"  {locale}: texts + {len(PICTURES)} pictures")
    status()


def own_pictures():
    """Replaces the English pictures of every locale that has its own with the localized ones."""
    event = find_event(json.loads((ROOT / "store/event-spring-2027.json").read_text(encoding="utf-8"))["referenceName"])
    if event is None:
        sys.exit("no event yet: run create first")
    for locale, loc in localizations(event["id"]).items():
        wanted = {kind: picture_for(locale, kind) for kind in PICTURES}
        if all(path == PICTURES[kind] for kind, path in wanted.items()):
            continue
        for kind, shot in pictures_of(loc["id"]).items():
            asc.request("DELETE", f"/v1/appEventScreenshots/{shot['id']}")
        for kind, path in wanted.items():
            add_picture(loc["id"], kind, path)
        print(f"  {locale}: own pictures")
    status()


def status():
    items, _ = asc.get_all(f"/v1/apps/{APP}/appEvents", {"limit": 50})
    if not items:
        print("no events")
    for item in items:
        a = item["attributes"]
        print(f"{a['referenceName']} · {a.get('eventState')} · {a['badge']} · {a['purchaseRequirement']}")
        for schedule in a.get("territorySchedules") or []:
            print(f"  {len(schedule['territories'])} territories · publish {schedule['publishStart']} · "
                  f"{schedule['eventStart']} → {schedule['eventEnd']}")
        locs = localizations(item["id"])
        done = 0
        for loc in locs.values():
            shots = pictures_of(loc["id"])
            states = {k: (v["attributes"].get("assetDeliveryState") or {}).get("state") for k, v in shots.items()}
            done += all(s == "COMPLETE" for s in states.values()) and len(states) == len(PICTURES)
        print(f"  {len(locs)} locales, {done} with both pictures COMPLETE")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "create":
        create(args[1] if len(args) > 1 else ROOT / "store/event-spring-2027.json")
    elif args[0] == "own-pictures":
        own_pictures()
    elif args[0] == "status":
        status()
    else:
        raise SystemExit(__doc__)
