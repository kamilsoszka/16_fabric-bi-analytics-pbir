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
import hashlib
import json
import time
import sempy.fabric as fabric

# ==============================================================================
# 1. KONFIGURACJA
# ==============================================================================
SEMANTIC_MODEL_NAME = "sm_analytics_core"
SOURCE_REPORT_NAME = "rp_analytics_legacy"     # TYLKO ODCZYT (zostaje nietknięty!)
TARGET_REPORT_NAME = "rp_analytics_executive"  # DOCELOWY RAPORT PBIR
TARGET_DESCRIPTION = (
    "Executive Analytics Suite (PBIR) — clone & UI/UX upgrade of rp_analytics_legacy."
)

# False = 100% slicerów wyłącznie na dedykowanej stronie Filters (pełne KPI na stronach 1-8)
# True  = dodatkowo pokazuje dropdown Active Metric obok KPI na stronach analitycznych
SHOW_METRIC_ON_PAGES = False


# ==============================================================================
# 2. POMOCNICZE FUNKCJE PBIR & REST API
# ==============================================================================
def uid(prefix: str, key: str) -> str:
    return f"{prefix}_{hashlib.md5(key.encode('utf-8')).hexdigest()[:12]}"


def b64_json(obj: dict) -> str:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(raw).decode("utf-8")


def b64_decode_raw(payload_b64: str) -> bytes:
    return base64.b64decode(payload_b64)


def lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def solid_color(hex_code: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_code}'")}}


KPI_DISPLAY_NAMES = {
    "Sales": "Sales",
    "Margin": "Margin",
    "Margin_Pct": "Margin %",
    "Margin_Pct PP": "Margin % (PP)",
    "Margin_Pct SPLY": "Margin % (SPLY)",
    "03 Gap PP": "Gap vs PP",
    "03 Gap SPLY": "Gap vs SPLY",
    "YoY Sales Growth": "YoY Growth",
    "Net Sales YTD": "Sales YTD",
    "Net Sales LY": "Sales LY",
    "Sales Rolling 12M": "Rolling 12M",
    "Total Quantity": "Units Sold",
    "Transaction Count": "Transactions",
    "Active Customers Count": "Active Customers",
    "Sales per Store m2": "Sales / m²",
}


def meas_ref(entity: str, prop: str, display_name: str | None = None) -> dict:
    label = display_name or KPI_DISPLAY_NAMES.get(prop, prop)
    return {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
        "nativeQueryRef": prop,
        "displayName": label,
    }


def title_vc(text: str, subtitle: str | None = None) -> dict:
    vc = {
        "title": [
            {
                "properties": {
                    "show": lit("true"),
                    "text": lit(f"'{text}'"),
                }
            }
        ]
    }
    if subtitle:
        vc["subTitle"] = [
            {
                "properties": {
                    "show": lit("true"),
                    "text": lit(f"'{subtitle}'"),
                    "fontSize": lit("8.5D"),
                    "fontColor": solid_color("#64748B"),
                }
            }
        ]
    return vc


def make_visual_shell(
    schema_url: str,
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    tab_order: int,
    visual_type: str,
    query_state: dict | None = None,
    objects: dict | None = None,
    vc_objects: dict | None = None,
) -> dict:
    body: dict = {"visualType": visual_type, "drillFilterOtherVisuals": True}
    if query_state is not None:
        body["query"] = {"queryState": query_state}
    if objects:
        body["objects"] = objects
    if vc_objects:
        body["visualContainerObjects"] = vc_objects
    return {
        "$schema": schema_url,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": tab_order},
        "visual": body,
    }


def wait_for_lro(client: fabric.FabricRestClient, resp, expect_json: bool = False):
    if resp.status_code in (200, 201):
        return resp.json() if expect_json else resp
    if resp.status_code == 202:
        loc = resp.headers.get("Location")
        retry_after = int(resp.headers.get("Retry-After", "2"))
        rel_loc = loc.replace("https://api.fabric.microsoft.com/", "").lstrip("/")
        while True:
            time.sleep(max(retry_after, 2))
            status_resp = client.get(rel_loc)
            data = status_resp.json()
            state = data.get("status")
            print(f"LRO status: {state}")
            if state == "Succeeded":
                if not expect_json:
                    return status_resp
                res_loc = status_resp.headers.get("Location")
                if res_loc and res_loc != loc:
                    rel_res = res_loc.replace(
                        "https://api.fabric.microsoft.com/", ""
                    ).lstrip("/")
                    return client.get(rel_res).json()
                return client.get(f"{rel_loc.rstrip('/')}/result").json()
            if state in ("Failed", "Cancelled"):
                print("FAILURE DETAILS:", json.dumps(data, ensure_ascii=False))
                raise RuntimeError(f"Operation failed: {data.get('error')}")
    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text}")


# ==============================================================================
# 3. MOTYW WYKONAWCZY
# ==============================================================================
THEME_NAME = "AnalyticsExecTheme.json"

theme_json = {
    "name": "AnalyticsExecTheme",
    "dataColors": [
        "#2563EB",
        "#10B981",
        "#0EA5E9",
        "#F59E0B",
        "#6366F1",
        "#EC4899",
        "#14B8A6",
        "#64748B",
    ],
    "background": "#FFFFFF",
    "foreground": "#0F172A",
    "tableAccent": "#2563EB",
    "good": "#10B981",
    "neutral": "#F59E0B",
    "bad": "#EF4444",
    "textClasses": {
        "callout": {"fontSize": 15, "fontFace": "Segoe UI Semibold", "color": "#0F172A"},
        "title": {"fontSize": 10.5, "fontFace": "Segoe UI Semibold", "color": "#0F172A"},
        "header": {"fontSize": 9, "fontFace": "Segoe UI Semibold", "color": "#334155"},
        "label": {"fontSize": 8.5, "fontFace": "Segoe UI", "color": "#475569"},
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [
                    {"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}
                ],
                "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 10}],
                "dropShadow": [
                    {
                        "show": True,
                        "color": {"solid": {"color": "#0F172A"}},
                        "transparency": 94,
                        "position": "Outer",
                        "preset": "BottomRight",
                    }
                ],
                "title": [
                    {
                        "show": True,
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "fontSize": 10.5,
                        "fontFamily": "Segoe UI Semibold",
                        "alignment": "left",
                    }
                ],
                "visualHeader": [
                    {
                        "show": True,
                        "background": {"solid": {"color": "#F8FAFC"}},
                        "border": {"solid": {"color": "#E2E8F0"}},
                        "foreground": {"solid": {"color": "#475569"}},
                    }
                ],
                "categoryAxis": [
                    {
                        "labelColor": {"solid": {"color": "#475569"}},
                        "fontSize": 8,
                        "gridlineShow": False,
                    }
                ],
                "valueAxis": [
                    {
                        "labelColor": {"solid": {"color": "#64748B"}},
                        "fontSize": 8,
                        "gridlineShow": True,
                        "gridlineColor": {"solid": {"color": "#E2E8F0"}},
                        "gridlineStyle": "dotted",
                    }
                ],
                "legend": [{"labelColor": {"solid": {"color": "#475569"}}, "fontSize": 8}],
                "labels": [{"color": {"solid": {"color": "#334155"}}, "fontSize": 8}],
            }
        },
        "cardVisual": {
            "*": {
                "fillCustom": [
                    {
                        "$id": "default",
                        "show": True,
                        "fillColor": {"solid": {"color": "#FFFFFF"}},
                        "transparency": 0,
                    }
                ],
                "outline": [
                    {
                        "$id": "default",
                        "show": True,
                        "lineColor": {"solid": {"color": "#E2E8F0"}},
                        "weight": 1,
                    }
                ],
                "accentBar": [
                    {
                        "$id": "default",
                        "show": True,
                        "color": {"solid": {"color": "#2563EB"}},
                        "width": 4,
                        "position": "Left",
                    }
                ],
                "value": [
                    {
                        "$id": "default",
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "fontSize": 14.5,
                        "fontFamily": "Segoe UI Semibold",
                    }
                ],
                "label": [
                    {
                        "$id": "default",
                        "fontColor": {"solid": {"color": "#64748B"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                        "position": "aboveValue",
                    }
                ],
                "padding": [{"$id": "default", "paddingSelection": "Narrow"}],
                "shapeCustomRectangle": [
                    {"$id": "default", "tileShape": "rectangleRounded", "rectangleRoundedCurve": 8}
                ],
                "dropShadow": [
                    {
                        "$id": "default",
                        "show": True,
                        "color": {"solid": {"color": "#0F172A"}},
                        "transparency": 94,
                        "position": "Outer",
                        "preset": "BottomRight",
                    }
                ],
            }
        },
        "pivotTable": {
            "*": {
                "grid": [
                    {
                        "gridVertical": False,
                        "gridHorizontal": True,
                        "gridHorizontalColor": {"solid": {"color": "#F1F5F9"}},
                        "rowPadding": 3,
                        "outlineColor": {"solid": {"color": "#E2E8F0"}},
                    }
                ],
                "columnHeaders": [
                    {
                        "fontColor": {"solid": {"color": "#FFFFFF"}},
                        "backColor": {"solid": {"color": "#1E293B"}},
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                    }
                ],
                "rowHeaders": [
                    {
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "backColor": {"solid": {"color": "#F8FAFC"}},
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                    }
                ],
                "values": [
                    {
                        "fontColorPrimary": {"solid": {"color": "#0F172A"}},
                        "backColorPrimary": {"solid": {"color": "#FFFFFF"}},
                        "fontColorSecondary": {"solid": {"color": "#0F172A"}},
                        "backColorSecondary": {"solid": {"color": "#F8FAFC"}},
                        "fontSize": 8.5,
                    }
                ],
                "subTotals": [
                    {
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "backColor": {"solid": {"color": "#EFF6FF"}},
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                    }
                ],
                "total": [
                    {
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "backColor": {"solid": {"color": "#DBEAFE"}},
                        "fontFamily": "Segoe UI Semibold",
                        "fontSize": 8.5,
                    }
                ],
            }
        },
        "pageNavigator": {
            "*": {
                "background": [{"show": False}],
                "border": [{"show": False}],
                "dropShadow": [{"show": False}],
                "visualHeader": [{"show": False}],
                "fill": [
                    {
                        "$id": "default",
                        "fillColor": {"solid": {"color": "#1E293B"}},
                        "transparency": 0,
                    },
                    {
                        "$id": "hover",
                        "fillColor": {"solid": {"color": "#334155"}},
                        "transparency": 0,
                    },
                    {
                        "$id": "selected",
                        "fillColor": {"solid": {"color": "#2563EB"}},
                        "transparency": 0,
                    },
                ],
                "text": [
                    {
                        "$id": "default",
                        "fontColor": {"solid": {"color": "#CBD5E1"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                    {
                        "$id": "hover",
                        "fontColor": {"solid": {"color": "#FFFFFF"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                    {
                        "$id": "selected",
                        "fontColor": {"solid": {"color": "#FFFFFF"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                ],
                "outline": [
                    {
                        "$id": "default",
                        "show": True,
                        "lineColor": {"solid": {"color": "#334155"}},
                        "weight": 1,
                    },
                    {
                        "$id": "selected",
                        "show": True,
                        "lineColor": {"solid": {"color": "#3B82F6"}},
                        "weight": 1,
                    },
                ],
                "shape": [{"tileShape": "roundedRectangle", "roundEdge": 6}],
            }
        },
        "actionButton": {
            "*": {
                "icon": [{"$id": "default", "show": False}, {"$id": "disabled", "show": False}],
                "fill": [
                    {
                        "$id": "default",
                        "show": True,
                        "fillColor": {"solid": {"color": "#2563EB"}},
                        "transparency": 0,
                    },
                    {
                        "$id": "hover",
                        "show": True,
                        "fillColor": {"solid": {"color": "#1D4ED8"}},
                        "transparency": 0,
                    },
                    {
                        "$id": "disabled",
                        "show": True,
                        "fillColor": {"solid": {"color": "#1E293B"}},
                        "transparency": 0,
                    },
                ],
                "text": [
                    {
                        "$id": "default",
                        "show": True,
                        "text": "Reset Filters",
                        "fontColor": {"solid": {"color": "#FFFFFF"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                    {
                        "$id": "hover",
                        "show": True,
                        "text": "Reset Filters",
                        "fontColor": {"solid": {"color": "#FFFFFF"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                    {
                        "$id": "disabled",
                        "show": True,
                        "text": "Reset Filters",
                        "fontColor": {"solid": {"color": "#94A3B8"}},
                        "fontSize": 8.5,
                        "fontFamily": "Segoe UI Semibold",
                    },
                ],
                "outline": [
                    {
                        "$id": "default",
                        "show": True,
                        "lineColor": {"solid": {"color": "#3B82F6"}},
                        "weight": 1,
                    },
                    {
                        "$id": "disabled",
                        "show": True,
                        "lineColor": {"solid": {"color": "#334155"}},
                        "weight": 1,
                    },
                ],
                "shape": [{"tileShape": "roundedRectangle", "roundEdge": 6}],
            }
        },
        "slicer": {
            "*": {
                "background": [
                    {"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}
                ],
                "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 8}],
                "dropShadow": [
                    {
                        "show": True,
                        "color": {"solid": {"color": "#0F172A"}},
                        "transparency": 95,
                        "position": "Outer",
                        "preset": "BottomRight",
                    }
                ],
            }
        },
    },
}


# ==============================================================================
# 4. METADANE STRON
# ==============================================================================
PAGE_META = {
    "1d8cbcb04015981e30c8": {
        "displayName": "Anomalies",
        "title": "Anomaly Detection",
        "subtitle": "Daily time-series monitoring with automated outlier & trend detection",
        "chart_title": "Daily Metric Trend & Detected Anomalies",
        "chart_subtitle": "Hover over highlighted markers to inspect expected range and root-cause drivers",
        "kpis": ["Sales", "Margin", "Margin_Pct", "YoY Sales Growth"],
    },
    "687189bd93597a00becb": {
        "displayName": "Forecast",
        "title": "Sales Forecast",
        "subtitle": "Time-series projection with linear trend & confidence interval",
        "chart_title": "Historical Performance & Forward Forecast",
        "chart_subtitle": "Dashed trend line shows long-term trajectory; shaded band marks forecast uncertainty",
        "kpis": ["Sales", "Sales Rolling 12M", "Net Sales YTD", "YoY Sales Growth"],
    },
    "c59f2e7604430b8d8d00": {
        "displayName": "Pareto",
        "title": "Pareto Analysis (80/20)",
        "subtitle": "Product category contribution & cumulative share analysis",
        "chart_title": "Category Contribution & Cumulative Pareto Curve",
        "chart_subtitle": "Identifies vital few categories driving the majority of performance",
        "kpis": ["Sales", "Margin", "Total Quantity", "Active Customers Count"],
    },
    "f0024e03806c009c001d": {
        "displayName": "Period Comparisons",
        "title": "Period Comparisons",
        "subtitle": "Dynamic side-by-side comparison powered by Calculation Groups",
        "chart_title": "Calendar Hierarchy vs Period Comparisons Matrix",
        "chart_subtitle": "Drill down from Year → Quarter → Month → Date",
        "kpis": ["Sales", "Net Sales LY", "YoY Sales Growth", "Margin_Pct"],
    },
    "ff70a0e197ce1a339240": {
        "displayName": "Time Intelligence",
        "title": "Time Intelligence",
        "subtitle": "YTD, Rolling 12M, LY & growth calculations via Calculation Groups",
        "chart_title": "Time Intelligence Breakdown Matrix",
        "chart_subtitle": "Change Active Metric in Filters to recalculate every column dynamically",
        "kpis": ["Sales", "Net Sales YTD", "Net Sales LY", "Sales Rolling 12M"],
    },
    "d8f3937f1be85d0b57c7": {
        "displayName": "Decomposition Tree",
        "title": "Decomposition Tree",
        "subtitle": "Interactive root-cause exploration across all 15 business dimensions",
        "chart_title": "Multi-Dimensional Metric Breakdown",
        "chart_subtitle": "Click '+' on any node to drill down by High/Low value or chosen dimension",
        "kpis": ["Sales", "Margin", "Transaction Count", "Sales per Store m2"],
    },
    "a6169cb00ce1ba68187c": {
        "displayName": "Key Influencers",
        "title": "Key Influencers",
        "subtitle": "AI-driven analysis of product drivers impacting the selected metric",
        "chart_title": "Key Drivers & Top Segments",
        "chart_subtitle": "Evaluates Brand, Category and Product impact on overall performance",
        "kpis": ["Sales", "Margin", "Margin_Pct", "Active Customers Count"],
    },
    "4074d5e82d0029c1438e": {
        "displayName": "KPI Scorecard",
        "title": "KPI Scorecard",
        "subtitle": "Margin % performance vs Prior Period (PP) & Same Period Last Year (SPLY)",
        "chart_title": "Executive Margin KPIs: Goal, Gap & Status Trend",
        "chart_subtitle": "Drill down through the Calendar Hierarchy for period-level accountability",
        "kpis": ["Margin_Pct", "Margin_Pct PP", "03 Gap PP", "Margin_Pct SPLY", "03 Gap SPLY"],
    },
    "6ed80e0d791975e2520d": {
        "displayName": "Filters",
        "title": "Global Filter Control Center",
        "subtitle": "All selections synchronize automatically across every analytical page",
        "kpis": ["Sales", "Margin", "Margin_Pct", "Transaction Count"],
    },
}

FILTERS_PAGE_ID = "6ed80e0d791975e2520d"
LANDING_PAGE_ID = "687189bd93597a00becb"  # Forecast

FILTER_GRID = {
    "vstores.region": (16, 226),
    "vstores.store_type": (16, 310),
    "vstores.store_name": (16, 394),
    "vdates.year": (268, 226),
    "vdates.year_quarter": (268, 310),
    "vdates.year_month": (268, 394),
    "vcustomers.loyalty_segment": (520, 226),
    "vcustomers.city": (520, 310),
    "vcustomers.full_name": (520, 394),
    "vproducts.category": (772, 226),
    "vproducts.brand": (772, 310),
    "vproducts.product_name": (772, 394),
    "vpromotions.channel": (1024, 226),
    "vpromotions.promo_type": (1024, 310),
    "vpromotions.promo_name": (1024, 394),
}

FILTER_LABELS = {
    "Metric Selection.Metric": "Active Metric (charts only)",
    "vdates.year": "Year",
    "vdates.year_quarter": "Quarter",
    "vdates.year_month": "Month",
    "vcustomers.loyalty_segment": "Loyalty Segment",
    "vcustomers.city": "Customer City",
    "vcustomers.full_name": "Customer Name",
    "vproducts.category": "Category",
    "vproducts.brand": "Brand",
    "vproducts.product_name": "Product",
    "vpromotions.channel": "Channel",
    "vpromotions.promo_type": "Promo Type",
    "vpromotions.promo_name": "Promotion",
    "vstores.region": "Store Region",
    "vstores.store_type": "Store Type",
    "vstores.store_name": "Store Name",
}

FILTER_GROUPS = [
    (16, "STORE"),
    (268, "CALENDAR"),
    (520, "CUSTOMER"),
    (772, "PRODUCT"),
    (1024, "PROMOTION"),
]


# ==============================================================================
# 5. ELEMENTY WSPÓLNE
# ==============================================================================
def make_banner(schema_url: str, page_id: str, title: str, subtitle: str) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("hdr", f"{page_id}_hdr"),
        x=0, y=0, w=1280, h=48, z=30, tab_order=0,
        visual_type="textbox",
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": f"   ANALYTICS SUITE   |   {title}",
                                        "textStyle": {
                                            "fontFamily": "Segoe UI Semibold",
                                            "fontSize": "13.5pt",
                                            "color": "#FFFFFF",
                                        },
                                    }
                                ]
                            },
                            {
                                "textRuns": [
                                    {
                                        "value": f"     {subtitle}",
                                        "textStyle": {
                                            "fontFamily": "Segoe UI",
                                            "fontSize": "8pt",
                                            "color": "#94A3B8",
                                        },
                                    }
                                ]
                            },
                        ]
                    }
                }
            ]
        },
        vc_objects={
            "background": [
                {"properties": {"show": lit("true"), "color": solid_color("#0F172A"), "transparency": lit("0D")}}
            ],
            "border": [{"properties": {"show": lit("false")}}],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
            "visualHeader": [{"properties": {"show": lit("false")}}],
        },
    )


def make_nav_bg(schema_url: str, page_id: str) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("nbg", f"{page_id}_navbg"),
        x=0, y=48, w=1280, h=38, z=25, tab_order=5,
        visual_type="textbox",
        objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": ""}]}]}}]},
        vc_objects={
            "background": [
                {"properties": {"show": lit("true"), "color": solid_color("#0F172A"), "transparency": lit("0D")}}
            ],
            "border": [{"properties": {"show": lit("false")}}],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
            "visualHeader": [{"properties": {"show": lit("false")}}],
        },
    )


def make_reset_button(schema_url: str, page_id: str) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("rst", f"{page_id}_rst"),
        x=1132, y=8, w=132, h=32, z=60, tab_order=20,
        visual_type="actionButton",
        vc_objects={
            "background": [{"properties": {"show": lit("false")}}],
            "border": [{"properties": {"show": lit("false")}}],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
            "visualHeader": [{"properties": {"show": lit("false")}}],
            "visualLink": [{"properties": {"show": lit("true"), "type": lit("'ClearAllSlicers'")}}],
        },
    )


def make_kpi_strip(
    schema_url: str, page_id: str, measures: list[str], x: int, w: int, y: int = 92, h: int = 68
) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("kpi", f"{page_id}_kpi"),
        x=x, y=y, w=w, h=h, z=40, tab_order=100,
        visual_type="cardVisual",
        query_state={"Data": {"projections": [meas_ref("DAX", m) for m in measures]}},
        objects={
            "layout": [
                {
                    "properties": {
                        "orientation": lit("0L"),
                        "maxTiles": lit(f"{len(measures)}L"),
                        "cellPadding": lit("8L"),
                    }
                }
            ]
        },
        vc_objects={
            "background": [{"properties": {"show": lit("false")}}],
            "border": [{"properties": {"show": lit("false")}}],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
        },
    )


def make_section_header(schema_url: str, page_id: str, x: int, label: str) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("grp", f"{page_id}_{label}"),
        x=x, y=184, w=240, h=30, z=30, tab_order=40,
        visual_type="textbox",
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": f"   {label}",
                                        "textStyle": {
                                            "fontFamily": "Segoe UI Semibold",
                                            "fontSize": "8.5pt",
                                            "color": "#FFFFFF",
                                        },
                                    }
                                ]
                            }
                        ]
                    }
                }
            ]
        },
        vc_objects={
            "background": [
                {"properties": {"show": lit("true"), "color": solid_color("#1E293B"), "transparency": lit("0D")}}
            ],
            "border": [
                {"properties": {"show": lit("true"), "color": solid_color("#1E293B"), "radius": lit("6D")}}
            ],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
            "visualHeader": [{"properties": {"show": lit("false")}}],
        },
    )


def make_info_banner(schema_url: str, page_id: str) -> dict:
    return make_visual_shell(
        schema_url=schema_url,
        name=uid("tip", f"{page_id}_tip"),
        x=16, y=492, w=1248, h=52, z=20, tab_order=200,
        visual_type="textbox",
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": "   TIP:  ",
                                        "textStyle": {
                                            "fontFamily": "Segoe UI Semibold",
                                            "fontSize": "9pt",
                                            "color": "#2563EB",
                                        },
                                    },
                                    {
                                        "value": (
                                            "All 15 dimension slicers filter every chart AND every KPI card across all pages. "
                                            "'Active Metric' switches the main analytical charts dynamically while keeping "
                                            "Executive KPI cards locked to their true measures & formats."
                                        ),
                                        "textStyle": {
                                            "fontFamily": "Segoe UI",
                                            "fontSize": "8.5pt",
                                            "color": "#475569",
                                        },
                                    },
                                ]
                            }
                        ]
                    }
                }
            ]
        },
        vc_objects={
            "background": [
                {"properties": {"show": lit("true"), "color": solid_color("#EFF6FF"), "transparency": lit("0D")}}
            ],
            "border": [
                {"properties": {"show": lit("true"), "color": solid_color("#BFDBFE"), "radius": lit("8D")}}
            ],
            "dropShadow": [{"properties": {"show": lit("false")}}],
            "title": [{"properties": {"show": lit("false")}}],
            "visualHeader": [{"properties": {"show": lit("false")}}],
        },
    )


def style_dropdown_slicer(vj: dict, x: int, y: int, w: int, h: int, z: int, label: str):
    vj.pop("isHidden", None)
    vj["position"].update({"x": x, "y": y, "width": w, "height": h, "z": z})
    v = vj["visual"]
    objs = v.setdefault("objects", {})
    objs["data"] = [{"properties": {"mode": lit("'Dropdown'")}}]
    objs["header"] = [
        {
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{label}'"),
                "fontColor": solid_color("#475569"),
                "fontSize": lit("8.5D"),
                "fontFamily": lit("'Segoe UI Semibold'"),
            }
        }
    ]
    if "Active Metric" not in label:
        objs["selection"] = [{"properties": {"selectAllCheckboxEnabled": lit("true")}}]
    v["visualContainerObjects"] = {
        "title": [{"properties": {"show": lit("false")}}],
        "visualHeader": [{"properties": {"show": lit("false")}}],
        "background": [
            {"properties": {"show": lit("true"), "color": solid_color("#FFFFFF"), "transparency": lit("0D")}}
        ],
        "border": [
            {"properties": {"show": lit("true"), "color": solid_color("#CBD5E1"), "radius": lit("8D")}}
        ],
    }


def polish_main_visual(vj: dict, page_id: str, meta: dict):
    vj["position"].update({"x": 16, "y": 166, "width": 1248, "height": 542, "z": 20})
    v = vj["visual"]
    vtype = v.get("visualType")
    objs = v.setdefault("objects", {})

    vc = v.setdefault("visualContainerObjects", {})
    vc.update(title_vc(meta["chart_title"], meta["chart_subtitle"]))
    vc["background"] = [
        {"properties": {"show": lit("true"), "color": solid_color("#FFFFFF"), "transparency": lit("0D")}}
    ]
    vc["border"] = [
        {"properties": {"show": lit("true"), "color": solid_color("#E2E8F0"), "radius": lit("10D")}}
    ]
    vc["dropShadow"] = [
        {
            "properties": {
                "show": lit("true"),
                "color": solid_color("#0F172A"),
                "transparency": lit("94D"),
                "position": lit("'Outer'"),
                "preset": lit("'BottomRight'"),
            }
        }
    ]

    if vtype == "lineChart":
        objs["legend"] = [{"properties": {"show": lit("true"), "position": lit("'Top'")}}]
        objs["categoryAxis"] = [{"properties": {"showAxisTitle": lit("false"), "fontSize": lit("8.5D")}}]
        objs["valueAxis"] = [{"properties": {"showAxisTitle": lit("false"), "fontSize": lit("8.5D")}}]
        objs["labels"] = [{"properties": {"show": lit("true"), "fontSize": lit("7.5D")}}]
        objs["seriesLabels"] = [{"properties": {"show": lit("false")}}]
        if "trend" in objs and objs["trend"]:
            props = objs["trend"][0].setdefault("properties", {})
            props["lineColor"] = solid_color("#64748B")
            props["transparency"] = lit("25D")

    elif vtype == "lineClusteredColumnComboChart":
        print(f"[Pareto] Oryginalne klucze visual.objects: {list(objs.keys())}")
        # Usuwamy stare nadpisania kolorów/ramek, przez które słupki były puste i szare!
        for stale_key in ("dataPoint", "border", "columnStyles"):
            objs.pop(stale_key, None)
        objs["dataPoint"] = [
            {
                "selector": {"metadata": "DAX.Sales"},
                "properties": {"fill": solid_color("#2563EB")},
            },
            {
                "selector": {"metadata": "select1"},
                "properties": {"fill": solid_color("#10B981")},
            },
            {
                "selector": {"metadata": "select"},
                "properties": {"fill": solid_color("#0F172A")},
            },
        ]
        objs["legend"] = [{"properties": {"show": lit("true"), "position": lit("'Top'")}}]
        objs["categoryAxis"] = [{"properties": {"showAxisTitle": lit("false"), "fontSize": lit("8.5D")}}]
        objs["valueAxis"] = [{"properties": {"showAxisTitle": lit("false"), "fontSize": lit("8.5D")}}]
        objs["y2Axis"] = [{"properties": {"show": lit("true"), "showAxisTitle": lit("false")}}]
        objs["lineStyles"] = [
            {"properties": {"strokeWidth": lit("2.5D"), "showMarker": lit("true")}}
        ]
        objs["labels"] = [
            {"properties": {"show": lit("true"), "fontSize": lit("8D")}},
            {
                "selector": {"metadata": "DAX.Sales"},
                "properties": {
                    "show": lit("true"),
                    "labelPosition": lit("'InsideEnd'"),
                    "color": solid_color("#FFFFFF"),
                },
            },
        ]


def get_slicer_field(vj: dict) -> str | None:
    qs = vj.get("visual", {}).get("query", {}).get("queryState", {})
    projs = qs.get("Values", {}).get("projections", [])
    if projs:
        return projs[0].get("queryRef") or projs[0].get("nativeQueryRef")
    return None


# ==============================================================================
# 6. POBRANIE rp_analytics_legacy -> TRANSFORMACJA -> DEPLOY rp_analytics_executive
# ==============================================================================
client = fabric.FabricRestClient()
ws_id = fabric.get_workspace_id()
model_id = fabric.resolve_item_id(SEMANTIC_MODEL_NAME, item_type="SemanticModel", workspace=ws_id)
src_report_id = fabric.resolve_item_id(SOURCE_REPORT_NAME, item_type="Report", workspace=ws_id)

def_resp = client.post(f"v1/workspaces/{ws_id}/reports/{src_report_id}/getDefinition?format=PBIR")
src_def = wait_for_lro(client, def_resp, expect_json=True)
src_parts = src_def.get("definition", {}).get("parts", [])
print(f"Pobrano {len(src_parts)} części PBIR z '{SOURCE_REPORT_NAME}'.")

json_files: dict[str, dict] = {}
raw_files: dict[str, str] = {}
for part in src_parts:
    path = part["path"]
    if path.endswith(".json") or path == ".platform" or path.endswith(".pbir"):
        if "AccessibleOrchid" in path:
            continue
        json_files[path] = json.loads(b64_decode_raw(part["payload"]).decode("utf-8"))
    else:
        raw_files[path] = part["payload"]

sample_vis_schema = next(
    v["$schema"]
    for p, v in json_files.items()
    if p.endswith("/visual.json") and "$schema" in v
)

if ".platform" in json_files:
    json_files[".platform"]["metadata"]["displayName"] = TARGET_REPORT_NAME
    json_files[".platform"]["metadata"]["description"] = TARGET_DESCRIPTION
    json_files[".platform"]["config"]["logicalId"] = "00000000-0000-0000-0000-000000000000"

json_files["definition.pbir"]["datasetReference"] = {
    "byConnection": {"connectionString": f"semanticmodelid={model_id}"}
}

json_files[f"StaticResources/RegisteredResources/{THEME_NAME}"] = theme_json
rep_json = json_files["definition/report.json"]
base_ver = rep_json["themeCollection"]["baseTheme"]["reportVersionAtImport"]
rep_json["themeCollection"]["customTheme"] = {
    "name": THEME_NAME,
    "reportVersionAtImport": base_ver,
    "type": "RegisteredResources",
}
new_pkgs = []
for pkg in rep_json.get("resourcePackages", []):
    items = [it for it in pkg.get("items", []) if "AccessibleOrchid" not in it.get("name", "")]
    if items:
        pkg["items"] = items
        new_pkgs.append(pkg)
new_pkgs.append(
    {
        "name": "RegisteredResources",
        "type": "RegisteredResources",
        "items": [{"name": THEME_NAME, "path": THEME_NAME, "type": "CustomTheme"}],
    }
)
rep_json["resourcePackages"] = new_pkgs
rep_json.setdefault("settings", {}).update(
    {
        "useStylableVisualContainerHeader": True,
        "useEnhancedTooltips": True,
        "defaultDrillFilterOtherVisuals": True,
    }
)

pages_meta = json_files["definition/pages/pages.json"]
page_order = pages_meta["pageOrder"]
pages_meta["activePageName"] = LANDING_PAGE_ID

for pid in page_order:
    meta = PAGE_META.get(pid)
    if not meta:
        continue

    page_path = f"definition/pages/{pid}/page.json"
    pjson = json_files[page_path]
    pjson["displayName"] = meta["displayName"]
    pjson.pop("visibility", None)
    pjson["width"] = 1280
    pjson["height"] = 720
    pjson["displayOption"] = "FitToPage"
    pjson.setdefault("objects", {})["background"] = [
        {"properties": {"color": solid_color("#F1F5F9"), "transparency": lit("0D")}}
    ]

    vis_prefix = f"definition/pages/{pid}/visuals/"
    vis_paths = [p for p in list(json_files.keys()) if p.startswith(vis_prefix) and p.endswith("/visual.json")]
    show_metric_here = False
    metric_slicer_ids: list[str] = []

    for vp in vis_paths:
        vj = json_files[vp]
        vtype = vj.get("visual", {}).get("visualType")

        if vtype == "pageNavigator":
            vj["position"].update({"x": 12, "y": 51, "width": 1256, "height": 32, "z": 50})
            vj["visual"]["visualContainerObjects"] = {
                "background": [{"properties": {"show": lit("false")}}],
                "border": [{"properties": {"show": lit("false")}}],
                "dropShadow": [{"properties": {"show": lit("false")}}],
                "title": [{"properties": {"show": lit("false")}}],
                "visualHeader": [{"properties": {"show": lit("false")}}],
            }

        elif vtype == "slicer":
            field = get_slicer_field(vj)
            if field == "Metric Selection.Metric":
                metric_slicer_ids.append(vj["name"])

            if pid == FILTERS_PAGE_ID:
                if field == "Metric Selection.Metric":
                    style_dropdown_slicer(
                        vj, x=16, y=97, w=240, h=58, z=45, label=FILTER_LABELS[field]
                    )
                elif field in FILTER_GRID:
                    gx, gy = FILTER_GRID[field]
                    style_dropdown_slicer(
                        vj, x=gx, y=gy, w=240, h=64, z=40, label=FILTER_LABELS.get(field, field)
                    )
            else:
                if field == "Metric Selection.Metric" and SHOW_METRIC_ON_PAGES:
                    show_metric_here = True
                    style_dropdown_slicer(
                        vj, x=16, y=97, w=220, h=58, z=45, label="Active Metric (charts)"
                    )
                else:
                    # Zachowujemy syncGroup pod nieprzezroczystą kartą wykresu (z=0 < z=20)
                    vj["position"].update({"x": 24, "y": 176, "width": 160, "height": 48, "z": 0})

        elif vtype == "actionButton" and pid == FILTERS_PAGE_ID:
            vj["position"].update({"x": 1132, "y": 8, "width": 132, "height": 32, "z": 60})
            vj["visual"].pop("objects", None)
            vj["visual"]["visualContainerObjects"] = {
                "background": [{"properties": {"show": lit("false")}}],
                "border": [{"properties": {"show": lit("false")}}],
                "dropShadow": [{"properties": {"show": lit("false")}}],
                "title": [{"properties": {"show": lit("false")}}],
                "visualHeader": [{"properties": {"show": lit("false")}}],
                "visualLink": [{"properties": {"show": lit("true"), "type": lit("'ClearAllSlicers'")}}],
            }

        else:
            polish_main_visual(vj, pid, meta)

    # Tworzymy KPI Strip oraz dodatkowe elementy UI
    extras = [
        make_banner(sample_vis_schema, pid, meta["title"], meta["subtitle"]),
        make_nav_bg(sample_vis_schema, pid),
    ]
    if pid != FILTERS_PAGE_ID:
        extras.append(make_reset_button(sample_vis_schema, pid))
        kpi_vis = (
            make_kpi_strip(sample_vis_schema, pid, meta["kpis"], x=248, w=1016)
            if show_metric_here
            else make_kpi_strip(sample_vis_schema, pid, meta["kpis"], x=16, w=1248)
        )
        extras.append(kpi_vis)
    else:
        kpi_vis = make_kpi_strip(sample_vis_schema, pid, meta["kpis"], x=268, w=996)
        extras.append(kpi_vis)
        for gx, glabel in FILTER_GROUPS:
            extras.append(make_section_header(sample_vis_schema, pid, gx, glabel))
        extras.append(make_info_banner(sample_vis_schema, pid))

    for ev in extras:
        json_files[f"{vis_prefix}{ev['name']}/visual.json"] = ev

    # KLUCZOWA POPRAWKA: Blokujemy wpływ Calculation Group (Active Metric) na KPI Strip!
    if metric_slicer_ids:
        interactions = pjson.setdefault("visualInteractions", [])
        existing_pairs = {(it.get("source"), it.get("target")) for it in interactions}
        for ms_id in metric_slicer_ids:
            pair = (ms_id, kpi_vis["name"])
            if pair not in existing_pairs:
                interactions.append(
                    {"source": ms_id, "target": kpi_vis["name"], "type": "NoFilter"}
                )
        print(
            f"[{meta['displayName']}] Ustawiono NoFilter: "
            f"{metric_slicer_ids} -> {kpi_vis['name']}"
        )

# ==============================================================================
# 7. DEPLOYMENT DO FABRIC
# ==============================================================================
parts = [
    {"path": p, "payload": b64_json(obj), "payloadType": "InlineBase64"}
    for p, obj in json_files.items()
] + [
    {"path": p, "payload": b64_str, "payloadType": "InlineBase64"}
    for p, b64_str in raw_files.items()
]

existing_reports = client.get(f"v1/workspaces/{ws_id}/reports").json().get("value", [])
existing = next((r for r in existing_reports if r["displayName"] == TARGET_REPORT_NAME), None)

if existing is None:
    print(f"Tworzę '{TARGET_REPORT_NAME}' ({len(parts)} części PBIR)...")
    resp = client.post(
        f"v1/workspaces/{ws_id}/reports",
        json={
            "displayName": TARGET_REPORT_NAME,
            "description": TARGET_DESCRIPTION,
            "definition": {"parts": parts},
        },
    )
    wait_for_lro(client, resp)
    reports_after = client.get(f"v1/workspaces/{ws_id}/reports").json().get("value", [])
    report_id = next(r["id"] for r in reports_after if r["displayName"] == TARGET_REPORT_NAME)
else:
    report_id = existing["id"]
    print(f"Aktualizuję '{TARGET_REPORT_NAME}' (ID: {report_id}, {len(parts)} części)...")
    resp = client.post(
        f"v1/workspaces/{ws_id}/reports/{report_id}/updateDefinition",
        json={"definition": {"parts": [p for p in parts if p["path"] != ".platform"]}},
    )
    wait_for_lro(client, resp)

report_url = f"https://app.powerbi.com/groups/{ws_id}/reports/{report_id}"
print(f"\nGOTOWE! Otwórz raport '{TARGET_REPORT_NAME}':\n{report_url}")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
