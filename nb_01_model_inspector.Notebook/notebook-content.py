# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

import base64
import json
import time
import sempy.fabric as fabric

# ==============================================================================
# KONFIGURACJA (TYLKO ODCZYT - NIC NIE MODYFIKUJE)
# ==============================================================================
SEMANTIC_MODEL_NAME = "sm_analytics_core"
REPORT_NAME = "rp_analytics_legacy"


# ==============================================================================
# POMOCNICZE FUNKCJE REST API (OBSŁUGA LRO 202 + /result)
# ==============================================================================
def wait_for_lro_json(client: fabric.FabricRestClient, resp) -> dict:
    if resp.status_code in (200, 201):
        return resp.json()
    if resp.status_code == 202:
        loc = resp.headers.get("Location")
        retry_after = int(resp.headers.get("Retry-After", "2"))
        if not loc:
            raise RuntimeError("Brak nagłówka Location w odpowiedzi 202.")
        rel_loc = loc.replace("https://api.fabric.microsoft.com/", "").lstrip("/")
        while True:
            time.sleep(max(retry_after, 2))
            status_resp = client.get(rel_loc)
            data = status_resp.json()
            state = data.get("status")
            if state == "Succeeded":
                result_loc = status_resp.headers.get("Location")
                if result_loc and result_loc != loc:
                    rel_res = result_loc.replace(
                        "https://api.fabric.microsoft.com/", ""
                    ).lstrip("/")
                    return client.get(rel_res).json()
                return client.get(f"{rel_loc.rstrip('/')}/result").json()
            if state in ("Failed", "Cancelled"):
                raise RuntimeError(f"Operacja nie powiodła się: {json.dumps(data)}")
    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")


def decode_json_part(payload_b64: str):
    raw = base64.b64decode(payload_b64).decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def get_report_definition(client, ws_id: str, report_id: str) -> tuple[str, list[dict]]:
    # Próbujemy najpierw PBIR, w razie błędu pobieramy domyślny format (PBIR-Legacy)
    for query in ("?format=PBIR", ""):
        resp = client.post(
            f"v1/workspaces/{ws_id}/reports/{report_id}/getDefinition{query}"
        )
        if resp.status_code in (200, 201, 202):
            body = wait_for_lro_json(client, resp)
            parts = body.get("definition", {}).get("parts", [])
            paths = [p["path"] for p in parts]
            fmt = (
                "PBIR"
                if any(p.startswith("definition/pages/") for p in paths)
                else "PBIR-Legacy"
            )
            return fmt, parts
    raise RuntimeError("Nie udało się pobrać definicji raportu.")


# ==============================================================================
# EKSTRAKCJA STRUKTURY RAPORTU (PBIR ORAZ PBIR-LEGACY)
# ==============================================================================
def summarize_pbir(parts: list[dict]) -> dict:
    files = {p["path"]: decode_json_part(p["payload"]) for p in parts}
    pages_meta = files.get("definition/pages/pages.json", {})
    page_order = pages_meta.get("pageOrder", [])

    # Bookmarki
    bookmarks = []
    for path, content in sorted(files.items()):
        if path.startswith("definition/bookmarks/") and path.endswith(".bookmark.json"):
            bookmarks.append(
                {
                    "name": content.get("name"),
                    "displayName": content.get("displayName"),
                }
            )

    # Zasoby (motywy / obrazy)
    resources = [
        path for path in sorted(files.keys()) if path.startswith("StaticResources/")
    ]

    # Strony i wizualizacje
    pages_summary = []
    for pid in page_order:
        page_json = files.get(f"definition/pages/{pid}/page.json", {})
        vis_prefix = f"definition/pages/{pid}/visuals/"
        visuals = []
        for path, vj in sorted(files.items()):
            if path.startswith(vis_prefix) and path.endswith("/visual.json"):
                v_body = vj.get("visual", {})
                v_type = v_body.get("visualType")
                pos = vj.get("position", {})
                qs = v_body.get("query", {}).get("queryState", {})
                bindings = {}
                for role, role_val in qs.items():
                    refs = [
                        pr.get("queryRef") or pr.get("nativeQueryRef")
                        for pr in role_val.get("projections", [])
                    ]
                    if refs:
                        bindings[role] = refs

                # Wykryj funkcje analityczne i linki przycisków
                objs = v_body.get("objects", {})
                vc_objs = v_body.get("visualContainerObjects", {})
                analytics_keys = [
                    k
                    for k in objs.keys()
                    if any(
                        tok in k.lower()
                        for tok in (
                            "forecast",
                            "anomaly",
                            "trend",
                            "percentile",
                            "reference",
                            "average",
                            "median",
                            "constant",
                        )
                    )
                ]
                link_info = None
                if "visualLink" in vc_objs:
                    props = vc_objs["visualLink"][0].get("properties", {})
                    link_info = {
                        k: v.get("expr", {}).get("Literal", {}).get("Value")
                        for k, v in props.items()
                    }
                btn_text = None
                if v_type == "actionButton" and "text" in objs:
                    for entry in objs["text"]:
                        t_val = (
                            entry.get("properties", {})
                            .get("text", {})
                            .get("expr", {})
                            .get("Literal", {})
                            .get("Value")
                        )
                        if t_val:
                            btn_text = t_val.strip("'")
                            break

                v_item = {
                    "id": vj.get("name"),
                    "type": v_type,
                    "pos": [
                        round(pos.get("x", 0)),
                        round(pos.get("y", 0)),
                        round(pos.get("width", 0)),
                        round(pos.get("height", 0)),
                    ],
                }
                if bindings:
                    v_item["fields"] = bindings
                if analytics_keys:
                    v_item["analytics"] = analytics_keys
                if link_info:
                    v_item["link"] = link_info
                if btn_text:
                    v_item["text"] = btn_text
                visuals.append(v_item)

        pages_summary.append(
            {
                "id": pid,
                "displayName": page_json.get("displayName"),
                "size": [page_json.get("width"), page_json.get("height")],
                "visibility": page_json.get("visibility", "Visible"),
                "visual_count": len(visuals),
                "visuals": visuals,
            }
        )

    return {
        "format": "PBIR",
        "part_count": len(parts),
        "resources": resources,
        "bookmarks": bookmarks,
        "pages": pages_summary,
    }


def summarize_legacy(parts: list[dict]) -> dict:
    files = {p["path"]: decode_json_part(p["payload"]) for p in parts}
    rep = files.get("report.json", {})
    cfg = rep.get("config", "{}")
    if isinstance(cfg, str):
        try:
            cfg = json.loads(cfg)
        except Exception:
            cfg = {}
    bookmarks = [
        {"name": b.get("name"), "displayName": b.get("displayName")}
        for b in cfg.get("bookmarks", [])
    ]
    pages_summary = []
    for sec in sorted(rep.get("sections", []), key=lambda s: s.get("ordinal", 0)):
        visuals = []
        for vc in sec.get("visualContainers", []):
            vc_cfg = json.loads(vc.get("config", "{}")) if isinstance(vc.get("config"), str) else {}
            sv = vc_cfg.get("singleVisual", {})
            v_type = sv.get("visualType")
            projs = {
                role: [p.get("queryRef") for p in items]
                for role, items in sv.get("projections", {}).items()
            }
            objs = sv.get("objects", {})
            analytics_keys = [
                k
                for k in objs.keys()
                if any(
                    tok in k.lower()
                    for tok in ("forecast", "anomaly", "trend", "reference", "average")
                )
            ]
            v_item = {
                "id": vc_cfg.get("name"),
                "type": v_type,
                "pos": [
                    round(vc.get("x", 0)),
                    round(vc.get("y", 0)),
                    round(vc.get("width", 0)),
                    round(vc.get("height", 0)),
                ],
            }
            if projs:
                v_item["fields"] = projs
            if analytics_keys:
                v_item["analytics"] = analytics_keys
            visuals.append(v_item)

        pages_summary.append(
            {
                "id": sec.get("name"),
                "displayName": sec.get("displayName"),
                "size": [sec.get("width"), sec.get("height")],
                "visual_count": len(visuals),
                "visuals": visuals,
            }
        )
    return {
        "format": "PBIR-Legacy",
        "part_count": len(parts),
        "bookmarks": bookmarks,
        "pages": pages_summary,
    }


# ==============================================================================
# URUCHOMIENIE INSPEKCJI
# ==============================================================================
client = fabric.FabricRestClient()
ws_id = fabric.get_workspace_id()
model_id = fabric.resolve_item_id(
    SEMANTIC_MODEL_NAME, item_type="SemanticModel", workspace=ws_id
)
report_id = fabric.resolve_item_id(
    REPORT_NAME, item_type="Report", workspace=ws_id
)

# 1. Raport
fmt, parts = get_report_definition(client, ws_id, report_id)
report_summary = summarize_pbir(parts) if fmt == "PBIR" else summarize_legacy(parts)

# 2. Model semantyczny (tabele i miary)
model_summary = {"tables": [], "measures": []}
try:
    tdf = fabric.list_tables(dataset=model_id, workspace=ws_id)
    model_summary["tables"] = tdf["Name"].tolist() if "Name" in tdf.columns else []
except Exception as e:
    model_summary["tables_error"] = str(e)

try:
    mdf = fabric.list_measures(dataset=model_id, workspace=ws_id)
    for _, row in mdf.iterrows():
        model_summary["measures"].append(
            {
                "table": row.get("Table Name"),
                "name": row.get("Measure Name"),
                "format": row.get("Format String"),
            }
        )
except Exception as e:
    model_summary["measures_error"] = str(e)

# 3. Czytelny raport wyjściowy
output = {
    "workspace_id": ws_id,
    "semantic_model": {"name": SEMANTIC_MODEL_NAME, "id": model_id, **model_summary},
    "report": {"name": REPORT_NAME, "id": report_id, **report_summary},
}

print("=== INSPECTOR_OUTPUT_START ===")
print(json.dumps(output, ensure_ascii=False, indent=2))
print("=== INSPECTOR_OUTPUT_END ===")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
