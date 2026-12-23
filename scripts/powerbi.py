"""Build a portable Power BI project from the cleaned loans and test predictions."""
import base64
import json
import zlib
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi"
REPORT = OUT / "LoanRisk.Report"
MODEL = OUT / "LoanRisk.SemanticModel"
DEFINITION = REPORT / "definition"
BASE = "https://developer.microsoft.com/json-schemas/fabric/item/"
SIZES = ["1. Up to $50k", "2. Over $50k to $250k", "3. Over $250k to $1m", "4. Over $1m"]
NUMBER = "#,0"
USD = "$#,0.00"
PERCENT = "0.00%"


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def snapshot():
    keys = ["FY", "Size", "Collateral", "Product", "Structure"]
    scores = pd.read_csv(ROOT / "data/processed/test_scores.csv").set_index("loan_row_id")
    if not scores.index.is_unique:
        raise ValueError("Duplicate test loan ID")
    parts = []
    columns = ["loan_row_id", "ApprovalFY", "GrossApproval", "GrossChargeOffAmount", "default_flag",
               "BusinessType", "FixedorVariableInterestInd", "RevolverStatus", "CollateralInd"]
    for chunk in pd.read_csv(ROOT / "data/processed/loans_clean.csv", usecols=columns, chunksize=50000):
        chunk["FY"] = chunk.ApprovalFY
        chunk["Size"] = pd.cut(chunk.GrossApproval, [0, 50000, 250000, 1000000, float("inf")],
                               labels=SIZES)
        chunk["Collateral"] = chunk.CollateralInd.map({"Y": "Secured", "N": "No collateral"})
        chunk["Product"] = (chunk.FixedorVariableInterestInd.map({"F": "Fixed", "V": "Variable"})
                            + chunk.RevolverStatus.map({"Y": " revolving", "N": " term"}))
        chunk["Structure"] = chunk.BusinessType.str.title()
        chunk["Approved"] = (chunk.GrossApproval * 100).round().astype("int64")
        chunk["Loss"] = (chunk.GrossChargeOffAmount * 100).round().astype("int64")
        if chunk[keys].isna().any().any():
            raise ValueError("Unmapped portfolio category")
        parts.append(chunk.groupby(keys, observed=True).agg(
            Loans=("default_flag", "size"), Defaults=("default_flag", "sum"),
            Approved=("Approved", "sum"), Loss=("Loss", "sum")))
        test = chunk[chunk.ApprovalFY >= 2018].set_index("loan_row_id")
        matched = scores.loc[test.index]
        if not test.default_flag.equals(matched.default_flag) or not test.Loss.equals(matched.loss_cents):
            raise ValueError("Test outcomes do not match the cleaned loans")
        scores.loc[test.index, "FY"] = test.FY
    portfolio = pd.concat(parts).groupby(level=keys, observed=True).sum().reset_index()
    if scores.FY.isna().any() or scores.band.isna().any():
        raise ValueError("Unmatched prediction")
    scores["FY"] = scores.FY.astype(int)
    decisions = scores.groupby(["FY", "band"]).agg(
        Loans=("default_flag", "size"), Defaults=("default_flag", "sum"), Loss=("loss_cents", "sum")
    ).reset_index()
    control = pd.read_csv(ROOT / "reports/sql/query_01.csv").iloc[0]
    assert portfolio.Loans.sum() == control.loans and portfolio.Defaults.sum() == control.defaults
    assert portfolio.Approved.sum() == round(control.approved_usd * 100)
    assert portfolio.Loss.sum() == round(control.gross_loss_usd * 100)
    for band in pd.read_csv(ROOT / "reports/model/bands.csv").itertuples():
        group = decisions[decisions.band == band.band]
        assert group.Loans.sum() == band.loans and group.Defaults.sum() == band.defaults
        assert group.Loss.sum() == round(band.gross_loss_usd * 100)
    print(portfolio.sum(numeric_only=True), decisions.to_string(index=False))
    return portfolio.values.tolist(), decisions.values.tolist()


def measure(name, expression, fmt=NUMBER):
    return dict(name=name, expression=expression, formatString=fmt)


def table(name, fields, rows, measures):
    # Store only aggregate rows. Native Power Query decodes the local snapshot on refresh.
    payload = json.dumps(rows, separators=(",", ":")).encode()
    data = base64.b64encode(zlib.compress(payload)[2:-4]).decode()
    types = ", ".join(key + " = " + ("Int64.Type" if kind == "int64" else "text")
                      for key, kind in fields.items())
    expression = ('let\n    Packed = Binary.FromText("' + data + '", BinaryEncoding.Base64),\n'
                  '    Rows = Json.Document(Binary.Decompress(Packed, Compression.Deflate))\n'
                  'in\n    Table.FromRows(Rows, type table [' + types + '])')
    columns = [dict(name=k, dataType=v, sourceColumn=k, summarizeBy="none",
                    isHidden=k in ["Loans", "Defaults", "Approved", "Loss"] or
                    (k == "FY" and name == "Portfolio")) for k, v in fields.items()]
    return dict(name=name, columns=columns, measures=measures, partitions=[
        dict(name=name, mode="import", source=dict(type="m", expression=expression.splitlines()))])


def semantic_model():
    portfolio, decisions = snapshot()
    totals = [
        measure("Resolved loans", "SUM(Portfolio[Loans])"),
        measure("Charge-offs", "SUM(Portfolio[Defaults])"),
        measure("Repaid loans", "[Resolved loans] - [Charge-offs]"),
        measure("Default rate", "DIVIDE([Charge-offs], [Resolved loans])", PERCENT),
        measure("Approved USD", "DIVIDE(SUM(Portfolio[Approved]), 100)", USD),
        measure("Gross loss USD", "DIVIDE(SUM(Portfolio[Loss]), 100)", USD),
        measure("Loss to approval", "DIVIDE([Gross loss USD], [Approved USD])", PERCENT),
        measure("Loss per default", "DIVIDE([Gross loss USD], [Charge-offs])", USD),
    ]
    tests = [
        measure("Test loans", "SUM(Decisions[Loans])"),
        measure("Test defaults", "SUM(Decisions[Defaults])"),
        measure("Test repaid", "[Test loans] - [Test defaults]"),
        measure("Band default rate", "DIVIDE([Test defaults], [Test loans])", PERCENT),
        measure("Test gross loss", "DIVIDE(SUM(Decisions[Loss]), 100)", USD),
        measure("Review loans", 'CALCULATE([Test loans], Decisions[Band] = "Review")'),
        measure("Repaid rejected", 'CALCULATE([Test repaid], Decisions[Band] = "Reject")'),
        measure("Defaults captured", 'CALCULATE([Test defaults], Decisions[Band] = "Reject")'),
        measure("Potential gross savings", 'CALCULATE([Test gross loss], Decisions[Band] = "Reject")', USD),
        measure("Reject precision", 'CALCULATE([Band default rate], Decisions[Band] = "Reject")', PERCENT),
        measure("Reject recall", "DIVIDE([Defaults captured], CALCULATE([Test defaults], REMOVEFILTERS(Decisions[Band])))", PERCENT)
    ]
    columns = dict(FY="int64", Size="string", Collateral="string", Product="string", Structure="string",
                   Loans="int64", Defaults="int64", Approved="int64", Loss="int64")
    decision_fields = dict(FY="int64", Band="string", Loans="int64", Defaults="int64", Loss="int64")
    tables = [table("Cohort", {"FY": "int64"}, [[y] for y in range(2010, 2020)], []),
              table("Portfolio", columns, portfolio, totals), table("Decisions", decision_fields, decisions, tests)]
    links = [dict(name=str(uuid5(NAMESPACE_URL, name)), fromTable=name, fromColumn="FY",
                  toTable="Cohort", toColumn="FY", crossFilteringBehavior="oneDirection")
             for name in ["Portfolio", "Decisions"]]
    write(MODEL / "definition.pbism", {"version": "1.0", "settings": {}})
    write(MODEL / "model.bim", dict(name="LoanRisk", compatibilityLevel=1600,
          model=dict(culture="en-US", defaultPowerBIDataSourceVersion="powerBI_V3",
                     tables=tables, relationships=links)))
    dax = ["-- DAX query view. Run this query to check both populations."]
    for m in totals + tests:
        if len(dax) == 1:
            dax.append("DEFINE")
        owner = "Portfolio" if m in totals else "Decisions"
        dax.append(f"    MEASURE {owner}[{m['name']}] = {m['expression']}")
    dax.append('EVALUATE ROW("Loans", [Resolved loans], "Defaults", [Charge-offs], "Gross loss", [Gross loss USD], "Test", [Test loans], "Recall", [Reject recall])')
    (OUT / "measures.dax").write_text("\n".join(dax), encoding="utf-8")
    return {m["name"]: t["name"] for t in tables for m in t["measures"]}


def schema(kind, version):
    return BASE + "report/definition/" + kind + "/" + version + "/schema.json"


def literal(value):
    return {"expr": {"Literal": {"Value": value}}}


def projection(field, owners):
    if field in owners:
        entity, prop, kind = owners[field], field, "Measure"
    else:
        entity, prop = field.split(".")
        kind = "Column"
    node = {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}
    return {"field": {kind: node}, "queryRef": entity + "." + prop, "nativeQueryRef": prop}


def visual(page, number, kind, title, rect, roles, owners):
    name = f"{number:020x}"
    x, y, w, h = rect
    state = {role: {"projections": [projection(f, owners) for f in fields]} for role, fields in roles.items()}
    # Keep the same report bindings and style every page on a shared grid.
    ink, teal, blue, muted = "#132E49", "#007D76", "#315FB4", "#496378"
    accent = teal if number == 7 else blue
    def color(hex_code):
        return {"solid": {"color": literal("'" + hex_code + "'")}}

    def props(**values):
        return [{"properties": values}]

    on, off = literal("true"), literal("false")
    container = dict(
        title=props(show=on, text=literal("'" + title + "'"), bold=on,
                    fontSize=literal("14D"), fontColor=color(ink),
                    alignment=literal("'center'" if kind == "card" else "'left'")),
        background=props(show=on, color=color("#FFFFFF"), transparency=literal("0D")),
        border=props(show=on, color=color("#DCE5EF"), radius=literal("10D"), width=literal("1D")))
    query = dict(queryState=state)
    view = dict(visualType=kind, query=query, visualContainerObjects=container)
    if kind == "card":
        shade = [ink, blue, teal, "#A44727"][number-3]
        container["title"] = props(show=on, text=literal("'" + title + "'"), bold=on,
                                   fontSize=literal("13D"), fontColor=color(muted), alignment=literal("'center'"))
        view["objects"] = dict(categoryLabels=props(show=off),
            labels=props(fontSize=literal("30D"), color=color(shade),
                         labelDisplayUnits=literal("0D" if "USD" in title else "1D")))
    elif kind == "slicer":
        view["objects"] = dict(data=props(mode=literal("'Dropdown'")), header=props(show=off),
                               items=props(textSize=literal("12D"), fontColor=color(ink)))
    elif kind == "textbox":
        runs = [{"value": "  SBA 7(a)     /     " + page.name[-2:] + "       ",
                 "textStyle": {"fontSize": "14pt", "fontWeight": "bold", "color": "#72E2CF"}},
                {"value": title, "textStyle": {"fontSize": "23pt", "fontWeight": "bold", "color": "#FFFFFF"}},
                {"value": "       " + ["FY 2010–2019    •    Resolved loans", "Frequency and severity",
                           "FY 2018–2019    •    Test loans only"][int(page.name)-1],
                 "textStyle": {"fontSize": "14pt", "color": "#C8DBEE"}}]
        view = dict(visualType=kind, objects=dict(general=props(paragraphs=[{"textRuns": runs}])),
                    visualContainerObjects=dict(background=props(show=on, color=color(ink),
                    transparency=literal("0D")), border=props(show=on, color=color(ink), radius=literal("10D"))))
    elif kind == "tableEx":
        widths = [[165, 135, 128, 123, 128, 202, 193, 166],
                  [268, 175, 170, 165, 234, 228],
                  [212, 165, 168, 185, 218, 292]][int(page.name)-1]
        widths_by_field = [{"selector": {"metadata": col["queryRef"]},
                            "properties": {"value": literal(str(width) + "D")}}
                           for col, width in zip(state["Values"]["projections"], widths)]
        view["objects"] = dict(columnWidth=widths_by_field,
            grid=props(gridVertical=off, gridHorizontal=off, rowPadding=literal("4D"),
                       textSize=literal("12D")),
            columnHeaders=props(fontColor=color("#FFFFFF"), backColor=color("#234463"),
                                fontSize=literal("12D"), autoSizeColumnWidth=off, wordWrap=off),
            values=props(fontColorPrimary=color(ink), fontColorSecondary=color(ink),
                         backColorPrimary=color("#FFFFFF"), backColorSecondary=color("#F0F5FA"),
                         fontSize=literal("12D"), wordWrap=off),
            total=props(totals=on, fontColor=color("#005E59"), backColor=color("#DAF3ED"),
                        fontSize=literal("12D")))
        field = state["Values"]["projections"][0 if int(page.name) == 2 else 1]["field"]
        query["sortDefinition"] = {"sort": [{"field": field, "direction":
                                   "Ascending" if int(page.name) == 2 else "Descending"}]}
    else:
        rate = "rate" in roles["Y"][0]
        key = "Category" if int(page.name) == 1 else "Y"
        descending = int(page.name) == 2 or (int(page.name) == 3 and not rate)
        query["sortDefinition"] = {"sort": [{"field": state[key]["projections"][0]["field"],
                                  "direction": "Descending" if descending else "Ascending"}]}
        view["objects"] = dict(
            dataPoint=props(defaultColor=color(accent)),
            categoryAxis=props(show=on, showAxisTitle=off, axisType=literal("'Categorical'"),
                               fontSize=literal("11D"), labelColor=color(muted)),
            valueAxis=props(show=on, showAxisTitle=off, gridlineShow=on, gridlineColor=color("#E2EAF2"),
                            fontSize=literal("10D"), labelColor=color(muted)),
            labels=props(show=on, color=color(ink), fontSize=literal("11D"),
                         labelDisplayUnits=literal("1D" if rate else "1000000D"),
                         labelPrecision=literal("2D" if rate else "0D")))
        if kind == "lineChart":
            view["objects"]["lineStyles"] = props(showMarker=on, markerSize=literal("7D"),
                                                   strokeWidth=literal("3D"))
    write(page / "visuals" / name / "visual.json", {"$schema": schema("visualContainer", "2.1.0"),
          "name": name, "position": dict(x=x, y=y, width=w, height=h, z=number, tabOrder=number),
          "visual": view})


def report(owners):
    write(OUT / "LoanRisk.pbip", {"version": "1.0", "artifacts": [{"report": {"path": REPORT.name}}],
                                  "settings": {"enableAutoRecovery": True}})
    write(REPORT / "definition.pbir", {"version": "4.0", "datasetReference": {
          "byPath": {"path": "../" + MODEL.name}}})
    write(DEFINITION / "version.json", {"$schema": schema("versionMetadata", "1.0.0"), "version": "2.0.0"})
    write(DEFINITION / "report.json", {"$schema": schema("report", "2.1.0"), "themeCollection": {
        "baseTheme": {"name": "CY24SU10", "type": "SharedResources",
                      "reportVersionAtImport": "5.59"}}})
    pages = [
        ("Portfolio Overview", "Portfolio overview", "Cohort.FY",
         ["Resolved loans", "Charge-offs", "Default rate", "Gross loss USD"],
         [("lineChart", "Charge-off rate by approval FY", "Cohort.FY", "Default rate"),
          ("clusteredColumnChart", "Gross charge-offs by approval FY", "Cohort.FY", "Gross loss USD")],
         ["Portfolio.Structure", "Resolved loans", "Repaid loans", "Charge-offs", "Default rate",
          "Approved USD", "Gross loss USD", "Loss to approval"], "Business structure"),
        ("Risk Drivers", "Risk drivers", "Cohort.FY",
         ["Approved USD", "Default rate", "Loss per default", "Loss to approval"],
         [("clusteredBarChart", "Default rate by loan product", "Portfolio.Product", "Default rate"),
          ("clusteredBarChart", "Default rate by collateral status", "Portfolio.Collateral", "Default rate")],
         ["Portfolio.Size", "Resolved loans", "Charge-offs", "Default rate", "Gross loss USD", "Loss per default"],
         "Loan size and loss severity"),
        ("Approval Decision", "Approval simulation", "Decisions.FY",
         ["Test loans", "Review loans", "Defaults captured", "Repaid rejected"],
         [("clusteredColumnChart", "Charge-off rate by band", "Decisions.Band", "Band default rate"),
          ("clusteredColumnChart", "Gross charge-offs by band", "Decisions.Band", "Test gross loss")],
         ["Decisions.Band", "Test loans", "Test repaid", "Test defaults", "Band default rate", "Test gross loss"],
         "Simulated outcomes    •    Manual review recommended before any decline")
    ]
    order = []
    for i, (name, heading, slicer, cards, charts, fields, caption) in enumerate(pages, 1):
        pid = f"{i:020x}"
        order.append(pid)
        folder = DEFINITION / "pages" / pid
        write(folder / "page.json", {"$schema": schema("page", "1.4.0"), "name": pid, "displayName": name,
              "displayOption": "FitToPage", "width": 1360, "height": 784,
              "objects": {"background": [{"properties": {"color": {"solid": {"color": literal("'#EFF4F9'")}},
                                                         "transparency": literal("0D")}}]}})
        visual(folder, 1, "textbox", heading, (20, 18, 1088, 74), {}, owners)
        visual(folder, 2, "slicer", "Approval FY" if i < 3 else "Test FY", (1124, 18, 216, 74),
               {"Values": [slicer]}, owners)
        for j, card in enumerate(cards):
            visual(folder, j+3, "card", card, (20+j*334, 108, 318, 106), {"Values": [card]}, owners)
        for j, (kind, title, category, measure_name) in enumerate(charts):
            visual(folder, 7+j, kind, title, (20+j*668, 230, 652, 282),
                   {"Category": [category], "Y": [measure_name]}, owners)
        visual(folder, 9, "tableEx", caption, (20, 528, 1320, 238), {"Values": fields}, owners)
    write(DEFINITION / "pages/pages.json", {"$schema": schema("pagesMetadata", "1.0.0"),
                                             "pageOrder": order, "activePageName": order[0]})


if __name__ == "__main__":
    report(semantic_model())
