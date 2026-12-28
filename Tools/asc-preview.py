#!/usr/bin/env python3
"""App Preview upload for the Sunplot version that is being prepared.

    ASC_KEY_ID=... ASC_ISSUER_ID=... python3 Tools/asc-preview.py upload en-US IPHONE_67 \
        build/preview/Sunplot-AppPreview-886x1920.mp4 00:00:09:00
    ASC_KEY_ID=... ASC_ISSUER_ID=... python3 Tools/asc-preview.py status [en-US]
    ASC_KEY_ID=... ASC_ISSUER_ID=... python3 Tools/asc-preview.py remove en-US IPHONE_67

A rerun replaces the set, so a re-cut preview is safe to upload again. Apple processes the video
after the upload: read `status` until the state is COMPLETE (a FAILED state names its errors).
Only the primary locale gets a file; the other languages show "the next best available language".
Adapted from Tintaq/Tools/asc-preview.py.
"""
import hashlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import asc  # noqa: E402

APP = "6808525914"
EDITABLE = ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED",
            "WAITING_FOR_REVIEW", "INVALID_BINARY")


def editable_version():
    versions, _ = asc.get_all(f"/v1/apps/{APP}/appStoreVersions", {"limit": 10})
    for v in versions:
        if v["attributes"]["appStoreState"] in EDITABLE:
            return v
    raise SystemExit("no editable version")


def localization(version, locale):
    rows, _ = asc.get_all(f"/v1/appStoreVersions/{version['id']}/appStoreVersionLocalizations", {"limit": 50})
    for row in rows:
        if row["attributes"]["locale"] == locale:
            return row["id"]
    raise SystemExit(f"no localisation {locale}")


def sets_of(loc_id):
    return asc.get_all(f"/v1/appStoreVersionLocalizations/{loc_id}/appPreviewSets")[0]


def remove(loc_id, preview_type):
    for s in sets_of(loc_id):
        if s["attributes"]["previewType"] == preview_type:
            asc.request("DELETE", f"/v1/appPreviewSets/{s['id']}")
            print(f"{preview_type}: removed old set")


def upload(locale, preview_type, path, poster):
    version = editable_version()
    loc_id = localization(version, locale)
    file = pathlib.Path(path)
    data = file.read_bytes()
    remove(loc_id, preview_type)
    created = asc.request("POST", "/v1/appPreviewSets", {
        "data": {"type": "appPreviewSets", "attributes": {"previewType": preview_type},
                 "relationships": {"appStoreVersionLocalization": {
                     "data": {"type": "appStoreVersionLocalizations", "id": loc_id}}}}})["data"]
    reservation = asc.request("POST", "/v1/appPreviews", {
        "data": {"type": "appPreviews",
                 "attributes": {"fileName": file.name, "fileSize": len(data), "mimeType": "video/mp4"},
                 "relationships": {"appPreviewSet": {"data": {"type": "appPreviewSets", "id": created["id"]}}}}})
    asc.upload_asset(reservation, file)
    attributes = {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}
    if poster:
        attributes["previewFrameTimeCode"] = poster
    asc.request("PATCH", f"/v1/appPreviews/{reservation['data']['id']}", {
        "data": {"type": "appPreviews", "id": reservation["data"]["id"], "attributes": attributes}})
    print(f"{locale} {preview_type}: {file.name} ({len(data)} bytes) uploaded, poster {poster or 'default'}")


def status(locale):
    version = editable_version()
    print(f"version {version['attributes']['versionString']} · {version['attributes']['appStoreState']}")
    loc_id = localization(version, locale)
    for s in sets_of(loc_id):
        previews, _ = asc.get_all(f"/v1/appPreviewSets/{s['id']}/appPreviews")
        for p in previews:
            a = p["attributes"]
            state = a.get("videoDeliveryState") or {}
            errors = [e.get("description") or e.get("code") for e in (state.get("errors") or [])]
            print(f"{s['attributes']['previewType']}: {a['fileName']} · {state.get('state')} · poster "
                  f"{a.get('previewFrameTimeCode')} {errors if errors else ''}")
        if not previews:
            print(f"{s['attributes']['previewType']}: empty set")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    if args[0] == "upload":
        upload(args[1], args[2], args[3], args[4] if len(args) > 4 else None)
    elif args[0] == "status":
        status(args[1] if len(args) > 1 else "en-US")
    elif args[0] == "remove":
        remove(localization(editable_version(), args[1]), args[2])
    else:
        raise SystemExit(__doc__)
