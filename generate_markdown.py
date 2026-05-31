#!/usr/bin/env python3
"""Convert iceland_itinerary_readable.json to multi-file Markdown."""

from __future__ import annotations

import json
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_JSON = Path(r"C:\Users\User\Desktop\iceland_itinerary_readable.json")
OUTPUT_DIR = SCRIPT_DIR

MEAL_LABELS = {
    "breakfast": "早餐",
    "lunch": "午餐",
    "dinner": "晚餐",
}

PRICE_LEVEL_LABELS = {
    "free": "免費",
    "paid": "付費",
    "free_to_paid": "免費至付費",
}


def format_features(features: list[str] | None) -> str:
    if not features:
        return ""
    return "、".join(features)


def format_links(links: dict | None) -> str:
    if not links:
        return ""
    parts = []
    if links.get("googleMaps"):
        parts.append(f"[Google Maps]({links['googleMaps']})")
    if links.get("info"):
        parts.append(f"[官網/資訊]({links['info']})")
    return " · ".join(parts)


def price_level_label(level: str | None) -> str:
    if not level:
        return ""
    return PRICE_LEVEL_LABELS.get(level, level)


def escape_md(text: str | None) -> str:
    if not text:
        return "—"
    return text.replace("|", "\\|")


def render_attraction(attr: dict, catalog: dict | None) -> list[str]:
    lines: list[str] = []
    name = attr.get("name", "")
    order = attr.get("order", "")
    lines.append(f"### {order}. {name}")
    lines.append("")

    cat = catalog or {}
    attr_type = attr.get("type") or cat.get("type")
    price_level = attr.get("priceLevel") or cat.get("priceLevel")
    cost = attr.get("estimatedCostISK") or cat.get("estimatedCostISK")
    features = attr.get("features") or cat.get("features")

    meta_parts = []
    if attr_type:
        meta_parts.append(f"**類型：** {attr_type}")
    if price_level:
        meta_parts.append(f"**費用等級：** {price_level_label(price_level)}")
    if cost:
        meta_parts.append(f"**預估費用：** {cost}")
    if meta_parts:
        lines.append("- " + " · ".join(meta_parts))

    if features:
        lines.append(f"- **特色：** {format_features(features)}")

    description = cat.get("description")
    if description:
        lines.append(f"- **簡介：** {description}")

    link_str = format_links(cat.get("links"))
    if link_str:
        lines.append(f"- **連結：** {link_str}")

    lines.append("")
    return lines


def render_restaurant(rest: dict, catalog: dict | None, day_label: str) -> list[str]:
    lines: list[str] = []
    name = rest.get("name", "")
    lines.append(f"#### {name}")
    lines.append("")

    cat = catalog or {}
    price_level = rest.get("priceLevel") or cat.get("priceLevel")
    cost = rest.get("estimatedCostISK") or cat.get("estimatedCostISK")
    features = rest.get("features") or cat.get("features")

    if price_level:
        lines.append(f"- **價位：** {price_level}")
    if cost:
        lines.append(f"- **預估費用：** {cost}")
    if features:
        lines.append(f"- **特色：** {format_features(features)}")

    description = cat.get("description")
    if description:
        lines.append(f"- **簡介：** {description}")

    day_notes = cat.get("dayNotes") or {}
    if day_label in day_notes:
        lines.append(f"- **當日備註：** {day_notes[day_label]}")

    link_str = format_links(cat.get("links"))
    if link_str:
        lines.append(f"- **連結：** {link_str}")

    lines.append("")
    return lines


def render_day(day: dict, attr_catalog: dict, rest_catalog: dict) -> str:
    day_num = day["dayNumber"]
    date = day["date"]
    area = day["area"]
    day_label = day["dayLabel"]
    acc_name = (day.get("accommodation") or {}).get("name") or "—"
    overview = day.get("overview", {})

    lines: list[str] = [
        f"# Day {day_num} · {date} · {area}",
        "",
        f"**住宿：** {acc_name}",
        "",
    ]

    highlights = overview.get("highlightAttractions", [])
    if highlights:
        lines.append("## 今日重點")
        lines.append("")
        for h in highlights:
            lines.append(f"- {h}")
        lines.append("")

    main_meals = overview.get("mainRestaurantOptions", {})
    if main_meals:
        lines.append("### 精選餐飲")
        lines.append("")
        for meal_key, meal_label in MEAL_LABELS.items():
            options = main_meals.get(meal_key, [])
            if options:
                lines.append(f"- **{meal_label}：** {', '.join(options)}")
        lines.append("")

    lines.append("## 景點行程")
    lines.append("")
    for attr in sorted(day.get("attractions", []), key=lambda x: x.get("order", 0)):
        cat = attr_catalog.get(attr.get("attractionId", ""))
        lines.extend(render_attraction(attr, cat))

    lines.append("## 餐飲建議")
    lines.append("")
    meals = day.get("meals", {})
    for meal_key, meal_label in MEAL_LABELS.items():
        restaurants = meals.get(meal_key, [])
        if not restaurants:
            continue
        lines.append(f"### {meal_label}")
        lines.append("")
        for rest in restaurants:
            cat = rest_catalog.get(rest.get("restaurantId", ""))
            lines.extend(render_restaurant(rest, cat, day_label))

    lines.append("---")
    lines.append("")
    lines.append("← [返回總覽](../README.md)")
    lines.append("")
    return "\n".join(lines)


def render_readme(data: dict) -> str:
    meta = data["meta"]
    days = data["days"]
    date_range = meta["dateRange"]

    lines: list[str] = [
        f"# {meta['title']}",
        "",
        f"**日期：** {date_range['start']} ～ {date_range['end']}（共 {meta['totalDays']} 天）",
        "",
    ]

    notes = meta.get("notes", [])
    if notes:
        lines.append("## 說明")
        lines.append("")
        for note in notes:
            lines.append(f"- {note}")
        lines.append("")

    lines.append("## 行程速覽")
    lines.append("")
    lines.append("| 日期 | Day | 區域 | 住宿 | 詳細行程 |")
    lines.append("|------|-----|------|------|----------|")
    for day in days:
        acc = escape_md((day.get("accommodation") or {}).get("name"))
        day_file = f"day-{day['dayNumber']:02d}.md"
        lines.append(
            f"| {day['date']} | {day['dayLabel']} | {escape_md(day['area'])} | "
            f"{acc} | [查看](days/{day_file}) |"
        )
    lines.append("")

    lines.append("## 路線概覽")
    lines.append("")
    route_parts = [f"{d['dayLabel']} {d['area']}" for d in days]
    lines.append(" → ".join(route_parts))
    lines.append("")

    lines.append("## 參考資料")
    lines.append("")
    lines.append("- [景點參考表](catalogs/attractions.md)")
    lines.append("- [餐廳參考表](catalogs/restaurants.md)")
    lines.append("")

    lines.append("## 每日行程")
    lines.append("")
    for day in days:
        day_file = f"day-{day['dayNumber']:02d}.md"
        lines.append(
            f"- [Day {day['dayNumber']} · {day['date']} · {day['area']}](days/{day_file})"
        )
    lines.append("")

    return "\n".join(lines)


def render_attractions_catalog(attr_catalog: dict) -> str:
    lines: list[str] = [
        "# 景點參考表",
        "",
        f"共 {len(attr_catalog)} 個景點。依名稱排序。",
        "",
        "← [返回總覽](../README.md)",
        "",
    ]

    sorted_items = sorted(attr_catalog.items(), key=lambda x: x[1].get("name", ""))
    for attr_id, item in sorted_items:
        lines.append(f"## {item.get('name', attr_id)}")
        lines.append("")
        if item.get("type"):
            lines.append(f"- **類型：** {item['type']}")
        if item.get("priceLevel"):
            lines.append(
                f"- **費用等級：** {price_level_label(item['priceLevel'])}"
            )
        if item.get("estimatedCostISK"):
            lines.append(f"- **預估費用：** {item['estimatedCostISK']}")
        if item.get("features"):
            lines.append(f"- **特色：** {format_features(item['features'])}")
        if item.get("description"):
            lines.append(f"- **簡介：** {item['description']}")
        if item.get("sourceDays"):
            lines.append(f"- **出現天數：** {', '.join(item['sourceDays'])}")
        link_str = format_links(item.get("links"))
        if link_str:
            lines.append(f"- **連結：** {link_str}")
        lines.append("")

    return "\n".join(lines)


def render_restaurants_catalog(rest_catalog: dict) -> str:
    lines: list[str] = [
        "# 餐廳參考表",
        "",
        f"共 {len(rest_catalog)} 間餐廳。依名稱排序。",
        "",
        "← [返回總覽](../README.md)",
        "",
    ]

    sorted_items = sorted(rest_catalog.items(), key=lambda x: x[1].get("name", ""))
    for rest_id, item in sorted_items:
        lines.append(f"## {item.get('name', rest_id)}")
        lines.append("")
        if item.get("priceLevel"):
            lines.append(f"- **價位：** {item['priceLevel']}")
        if item.get("estimatedCostISK"):
            lines.append(f"- **預估費用：** {item['estimatedCostISK']}")
        if item.get("features"):
            lines.append(f"- **特色：** {format_features(item['features'])}")
        if item.get("description"):
            lines.append(f"- **簡介：** {item['description']}")
        if item.get("mealTypes"):
            meal_labels = [MEAL_LABELS.get(m, m) for m in item["mealTypes"]]
            lines.append(f"- **餐別：** {', '.join(meal_labels)}")
        if item.get("sourceDays"):
            lines.append(f"- **出現天數：** {', '.join(item['sourceDays'])}")
        day_notes = item.get("dayNotes") or {}
        if day_notes:
            lines.append("- **各日備註：**")
            for day_label, note in sorted(day_notes.items()):
                lines.append(f"  - {day_label}：{note}")
        link_str = format_links(item.get("links"))
        if link_str:
            lines.append(f"- **連結：** {link_str}")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    if not SOURCE_JSON.exists():
        raise FileNotFoundError(f"Source JSON not found: {SOURCE_JSON}")

    with SOURCE_JSON.open(encoding="utf-8") as f:
        data = json.load(f)

    days_dir = OUTPUT_DIR / "days"
    catalogs_dir = OUTPUT_DIR / "catalogs"
    days_dir.mkdir(parents=True, exist_ok=True)
    catalogs_dir.mkdir(parents=True, exist_ok=True)

    attr_catalog = data.get("catalogs", {}).get("attractions", {})
    rest_catalog = data.get("catalogs", {}).get("restaurants", {})

    for day in data["days"]:
        day_num = day["dayNumber"]
        day_path = days_dir / f"day-{day_num:02d}.md"
        day_path.write_text(
            render_day(day, attr_catalog, rest_catalog), encoding="utf-8"
        )
        print(f"Wrote {day_path}")

    readme_path = OUTPUT_DIR / "README.md"
    readme_path.write_text(render_readme(data), encoding="utf-8")
    print(f"Wrote {readme_path}")

    attr_cat_path = catalogs_dir / "attractions.md"
    attr_cat_path.write_text(render_attractions_catalog(attr_catalog), encoding="utf-8")
    print(f"Wrote {attr_cat_path}")

    rest_cat_path = catalogs_dir / "restaurants.md"
    rest_cat_path.write_text(render_restaurants_catalog(rest_catalog), encoding="utf-8")
    print(f"Wrote {rest_cat_path}")

    print("\nDone!")
    print(f"  Days: {len(data['days'])}")
    print(f"  Attractions catalog: {len(attr_catalog)}")
    print(f"  Restaurants catalog: {len(rest_catalog)}")


if __name__ == "__main__":
    main()
