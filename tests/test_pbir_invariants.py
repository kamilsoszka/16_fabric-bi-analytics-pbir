import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "rp_analytics_executive.Report"
PAGES_DIR = REPORT_DIR / "definition" / "pages"
EXPECTED_THEME = "AnalyticsExecTheme.json"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _get_slicer_field(vj: dict) -> str | None:
    projs = (
        vj.get("visual", {})
        .get("query", {})
        .get("queryState", {})
        .get("Values", {})
        .get("projections", [])
    )
    if projs:
        return projs[0].get("queryRef") or projs[0].get("nativeQueryRef")
    return None


def test_all_pbir_json_files_are_valid() -> None:
    assert REPORT_DIR.is_dir(), f"Missing report folder: {REPORT_DIR}"
    json_files = [
        p
        for p in REPORT_DIR.rglob("*")
        if p.is_file() and (p.suffix in {".json", ".pbir"} or p.name == ".platform")
    ]
    assert len(json_files) >= 50, "Unexpectedly few PBIR definition files."
    for jf in json_files:
        parsed = _load_json(jf)
        assert isinstance(parsed, dict), f"Expected JSON object in {jf}"


def test_legacy_orchid_theme_removed() -> None:
    report_json = _load_json(REPORT_DIR / "definition" / "report.json")
    raw_report = json.dumps(report_json)
    assert "AccessibleOrchid" not in raw_report, "Legacy theme still referenced!"
    for p in REPORT_DIR.rglob("*AccessibleOrchid*"):
        raise AssertionError(f"Legacy theme file still present: {p}")


def test_custom_theme_registered() -> None:
    theme_path = REPORT_DIR / "StaticResources" / "RegisteredResources" / EXPECTED_THEME
    assert theme_path.is_file(), f"Missing custom theme: {theme_path}"
    _load_json(theme_path)

    report_json = _load_json(REPORT_DIR / "definition" / "report.json")
    custom = report_json.get("themeCollection", {}).get("customTheme", {})
    assert custom.get("name") == EXPECTED_THEME


def test_nine_visible_pages_and_no_typos() -> None:
    pages_meta = _load_json(PAGES_DIR / "pages.json")
    page_order = pages_meta["pageOrder"]
    assert len(page_order) == 9, f"Expected 9 pages, got {len(page_order)}"

    display_names = []
    for pid in page_order:
        pjson = _load_json(PAGES_DIR / pid / "page.json")
        name = pjson.get("displayName", "")
        display_names.append(name)
        assert "Decompositon" not in name, f"Typo still present in page name: {name}"
        assert pjson.get("visibility") != "HiddenInViewMode", (
            f"Page '{name}' ({pid}) is hidden in view mode."
        )

    assert "Decomposition Tree" in display_names
    assert "Filters" in display_names


def test_metric_selection_isolated_from_kpi_strips() -> None:
    pages_meta = _load_json(PAGES_DIR / "pages.json")
    checked_pages = 0

    for pid in pages_meta["pageOrder"]:
        pjson = _load_json(PAGES_DIR / pid / "page.json")
        visuals = [
            _load_json(vp)
            for vp in (PAGES_DIR / pid / "visuals").glob("*/visual.json")
        ]
        metric_slicers = [
            v["name"]
            for v in visuals
            if v.get("visual", {}).get("visualType") == "slicer"
            and _get_slicer_field(v) == "Metric Selection.Metric"
        ]
        kpi_ids = {
            v["name"]
            for v in visuals
            if v.get("visual", {}).get("visualType") == "cardVisual"
        }

        if not metric_slicers:
            continue

        assert kpi_ids, f"No cardVisual KPI strip found on page {pid}"
        interactions = pjson.get("visualInteractions", [])
        for ms_id in metric_slicers:
            matched = [
                it
                for it in interactions
                if it.get("source") == ms_id
                and it.get("target") in kpi_ids
                and it.get("type") == "NoFilter"
            ]
            assert matched, (
                f"Page '{pjson.get('displayName')}' missing NoFilter interaction "
                f"from Metric Selection slicer ({ms_id}) to KPI strip ({kpi_ids})."
            )
            checked_pages += 1

    assert checked_pages >= 7, "Expected Metric Selection isolation on >= 7 pages."


def test_advanced_analytics_visuals_preserved() -> None:
    visual_types = set()
    has_forecast = False
    has_anomaly = False

    for vp in PAGES_DIR.glob("*/visuals/*/visual.json"):
        v = _load_json(vp).get("visual", {})
        visual_types.add(v.get("visualType"))
        objs = v.get("objects", {})
        if "forecast" in objs:
            has_forecast = True
        if "anomalyDetection" in objs:
            has_anomaly = True

    for required in (
        "lineChart",
        "lineClusteredColumnComboChart",
        "pivotTable",
        "decompositionTreeVisual",
        "keyDriversVisual",
        "pageNavigator",
        "cardVisual",
    ):
        assert required in visual_types, f"Missing required visual type: {required}"

    assert has_forecast, "Forecast configuration missing from PBIR report."
    assert has_anomaly, "Anomaly detection configuration missing from PBIR report."


def test_no_hardcoded_secrets() -> None:
    secret_patterns = [
        re.compile("gh" + r"p_[A-Za-z0-9]{20,}"),
        re.compile("github" + r"_pat_[A-Za-z0-9_]{20,}"),
        re.compile("AK" + r"IA[0-9A-Z]{16}"),
        re.compile("Account" + r"Key=[A-Za-z0-9+/=]{20,}"),
    ]
    scan_exts = {".json", ".pbir", ".py", ".md", ".yml", ".yaml", ".tmdl", ".ipynb"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.suffix not in scan_exts or path == Path(__file__):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in secret_patterns:
            assert not pat.search(text), f"Potential secret detected in {path}"
