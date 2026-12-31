"""Sonde : la base publique Layline (Harvard Dataverse, doi:10.7910/DVN/VH6GVH) est-elle lisible, jusqu'à quelle date, quelle taille ? Un essai."""
import requests

r = requests.get("https://dataverse.harvard.edu/api/datasets/:persistentId/", params={"persistentId": "doi:10.7910/DVN/VH6GVH"}, headers={"User-Agent": "us-trading-bot research"}, timeout=60); print("dataverse", r.status_code, r.text[:300] if not r.ok else "")
if r.ok:
    v = r.json()["data"]["latestVersion"]; print("dataverse version", v.get("versionNumber"), v.get("releaseTime"), v.get("license"), len(v["files"]), "fichiers")
    for f in v["files"]: print("dataverse", f["dataFile"]["id"], f.get("directoryLabel"), f["label"], f"{f['dataFile']['filesize'] / 1e6:.1f} Mo", f.get("restricted"))
