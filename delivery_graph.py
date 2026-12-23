"""Analyze observed food-delivery connections with breadth-first search."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import Counter, defaultdict, deque
from pathlib import Path
from statistics import median


DATASET = Path(__file__).parent / "data_asli" / "Food_Time new.csv"
OUTPUT_DIR = Path(__file__).with_name("outputs")
PERSON_ID = re.compile(r"^([A-Z]+)(RES\d+)DEL\d+$")
COORDINATE = re.compile(r"^-?\d+(?:\.\d+)*$")
CITY_RADIUS_KM = 100


def parse_coordinate(raw: str, axis: str) -> tuple[float | None, str]:
    """Recover the decimal point in malformed Indian latitude/longitude fields."""
    value = raw.strip()
    if not value or not COORDINATE.fullmatch(value):
        return None, "invalid"

    negative = value.startswith("-")
    unsigned = value.lstrip("-")
    if unsigned == "0":
        return None, "missing_zero"

    lower, upper = (6, 38) if axis == "lat" else (68, 98)
    if unsigned.count(".") <= 1:
        parsed = float(unsigned)
        if lower <= parsed <= upper:
            return parsed, "sign_corrected" if negative else "original"

    digits = unsigned.replace(".", "")
    positions = (1, 2) if axis == "lat" else (2,)
    candidates = [
        float(digits[:position] + "." + digits[position:])
        for position in positions
        if len(digits) > position
        and lower <= float(digits[:position] + "." + digits[position:]) <= upper
    ]
    if len(candidates) != 1:
        return None, "invalid"
    return candidates[0], "sign_and_decimal_corrected" if negative else "decimal_corrected"


def parse_distance(raw: str) -> float | None:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value > 0 else None


def haversine_km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a_lat, a_lon, b_lat, b_lon))
    delta_lat, delta_lon = lat2 - lat1, lon2 - lon1
    arc = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(arc))


def read_and_clean(path: Path) -> tuple[list[dict], list[dict], dict]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        raw_rows = list(csv.DictReader(source))

    prepared = []
    city_restaurants = defaultdict(list)
    status_counts = Counter()
    for row_number, raw in enumerate(raw_rows, start=2):
        match = PERSON_ID.fullmatch(raw["Delivery_person_ID"].strip())
        city = match.group(1) if match else None
        restaurant_id = "".join(match.groups()) if match else None
        coordinates = {}
        for field, key, axis in (
            ("Restaurant_latitude", "restaurant_lat", "lat"),
            ("Restaurant_longitude", "restaurant_lon", "lon"),
            ("Delivery_location_latitude", "delivery_lat", "lat"),
            ("Delivery_location_longitude", "delivery_lon", "lon"),
        ):
            coordinates[key], status = parse_coordinate(raw[field], axis)
            status_counts[f"{key}:{status}"] += 1
        if city and coordinates["restaurant_lat"] is not None and coordinates["restaurant_lon"] is not None:
            city_restaurants[city].append((coordinates["restaurant_lat"], coordinates["restaurant_lon"]))
        prepared.append((row_number, raw, city, restaurant_id, coordinates))

    city_centers = {
        city: (median(pair[0] for pair in pairs), median(pair[1] for pair in pairs))
        for city, pairs in city_restaurants.items()
    }
    cleaned, excluded = [], []
    reasons = Counter()
    for row_number, raw, city, restaurant_id, coords in prepared:
        reason = None
        if not restaurant_id:
            reason = "invalid_restaurant_id"
        elif coords["delivery_lat"] is None or coords["delivery_lon"] is None:
            reason = "invalid_delivery_coordinate"
        elif city not in city_centers:
            reason = "city_without_reference_coordinate"
        else:
            center_lat, center_lon = city_centers[city]
            if haversine_km(center_lat, center_lon, coords["delivery_lat"], coords["delivery_lon"]) > CITY_RADIUS_KM:
                reason = "delivery_far_from_city"

        if reason:
            reasons[reason] += 1
            excluded.append({"csv_row": row_number, "ID": raw["ID"], "reason": reason})
            continue

        cleaned.append({
            "csv_row": row_number,
            "ID": raw["ID"],
            "restaurant_id": restaurant_id,
            "city": city,
            "restaurant_lat": coords["restaurant_lat"],
            "restaurant_lon": coords["restaurant_lon"],
            "delivery_lat": round(coords["delivery_lat"], 6),
            "delivery_lon": round(coords["delivery_lon"], 6),
            "distance_km": parse_distance(raw["Distance (km)"]),
        })

    comparable_distances = [
        (haversine_km(row["restaurant_lat"], row["restaurant_lon"], row["delivery_lat"], row["delivery_lon"]), row["distance_km"])
        for row in cleaned
        if row["restaurant_lat"] is not None and row["restaurant_lon"] is not None and row["distance_km"] is not None
    ]
    source_ids = Counter(raw["ID"] for raw in raw_rows)
    report = {
        "source": path.name,
        "input_rows": len(raw_rows),
        "retained_rows": len(cleaned),
        "excluded_rows": len(excluded),
        "exclusion_reasons": dict(sorted(reasons.items())),
        "coordinate_statuses": dict(sorted(status_counts.items())),
        "missing_distance_in_retained_rows": sum(row["distance_km"] is None for row in cleaned),
        "repeated_source_id_groups": sum(count > 1 for count in source_ids.values()),
        "distance_crosscheck": {
            "comparable_rows": len(comparable_distances),
            "median_straight_line_km": round(median(straight for straight, _ in comparable_distances), 2),
            "median_source_distance_km": round(median(source for _, source in comparable_distances), 2),
            "straight_line_exceeds_source_by_over_5_km": sum(straight > source + 5 for straight, source in comparable_distances),
        },
        "city_validation_radius_km": CITY_RADIUS_KM,
        "notes": [
            "Restaurant coordinates equal to 0,0 are treated as missing; restaurant IDs still identify those routes.",
            "ID is retained as source text and is not used as a unique graph key.",
            "Coordinates with multiple decimal points are reconstructed and checked against Indian coordinate bounds and city centers.",
            "Negative coordinate signs are removed when the resulting point falls within India's coordinate bounds.",
            "Distance (km) and TARGET are not used to decide graph reachability.",
        ],
    }
    return cleaned, excluded, report


def delivery_vertex(city: str, lat: float, lon: float) -> str:
    return f"D:{city}:{lat:.6f},{lon:.6f}"


def build_graph(rows: list[dict]) -> tuple[dict[str, set[str]], Counter, dict[str, tuple]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    edge_orders = Counter()
    delivery_locations = {}
    for row in rows:
        restaurant = "R:" + row["restaurant_id"]
        destination = delivery_vertex(row["city"], row["delivery_lat"], row["delivery_lon"])
        adjacency[restaurant].add(destination)
        adjacency[destination].add(restaurant)
        edge_orders[(restaurant, destination)] += 1
        delivery_locations[destination] = (row["city"], row["delivery_lat"], row["delivery_lon"])
    return dict(adjacency), edge_orders, delivery_locations


def bfs(adjacency: dict[str, set[str]],start:str)->dict[str,int]:
    distances = {start: 0}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for neighbor in adjacency[current]:
            if neighbor not in distances:
                distances[neighbor] = distances[current] + 1
                queue.append(neighbor)
    return distances


def connected_components(adjacency: dict[str, set[str]]) -> tuple[list[dict], dict[str, int]]:
    components, membership = [], {}
    for vertex in adjacency:
        if vertex in membership:
            continue
        reached = bfs(adjacency, vertex)
        component_id = len(components) + 1
        for member in reached:
            membership[member] = component_id
        components.append({
            "component_id": component_id,
            "vertices": len(reached),
            "restaurants": sum(member.startswith("R:") for member in reached),
            "delivery_points": sum(member.startswith("D:") for member in reached),
        })
    return components, membership


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run(input_path: Path, output_dir: Path, requested_restaurant: str | None) -> dict:
    cleaned, excluded, cleaning_report = read_and_clean(input_path)
    adjacency, edge_orders, locations = build_graph(cleaned)
    if not adjacency:
        raise ValueError("No valid routes remain after cleaning.")
    components, membership = connected_components(adjacency)

    restaurants = sorted(vertex for vertex in adjacency if vertex.startswith("R:"))
    component_by_id = {item["component_id"]: item for item in components}
    if requested_restaurant:
        chosen = "R:" + requested_restaurant.removeprefix("R:")
        if chosen not in adjacency:
            raise ValueError(f"Restaurant {requested_restaurant!r} is not in the graph.")
    else:
        chosen = min(restaurants, key=lambda vertex: (
            -(component_by_id[membership[vertex]]["delivery_points"] - len(adjacency[vertex])),
            -component_by_id[membership[vertex]]["delivery_points"],
            vertex,
        ))

    reached = bfs(adjacency, chosen)
    restaurant_summary = []
    for vertex in restaurants:
        component = component_by_id[membership[vertex]]
        restaurant_summary.append({
            "restaurant_id": vertex.removeprefix("R:"),
            "component_id": component["component_id"],
            "direct_delivery_points": len(adjacency[vertex]),
            "reachable_delivery_points": component["delivery_points"],
            "component_restaurants": component["restaurants"],
        })

    reachable_rows = []
    for vertex, hops in reached.items():
        if not vertex.startswith("D:"):
            continue
        city, lat, lon = locations[vertex]
        reachable_rows.append({
            "restaurant_id": chosen.removeprefix("R:"),
            "component_id": membership[chosen],
            "delivery_vertex": vertex,
            "city": city,
            "delivery_lat": lat,
            "delivery_lon": lon,
            "bfs_hops": hops,
            "direct_from_selected_restaurant": int(hops == 1),
        })
    reachable_rows.sort(key=lambda row: (row["bfs_hops"], row["delivery_vertex"]))

    edges = [
        {
            "restaurant_id": restaurant.removeprefix("R:"),
            "delivery_vertex": destination,
            "observed_orders": count,
        }
        for (restaurant, destination), count in sorted(edge_orders.items())
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(output_dir / "cleaned_deliveries.csv", list(cleaned[0]), cleaned)
    write_csv(output_dir / "excluded_rows.csv", ["csv_row", "ID", "reason"], excluded)
    write_csv(output_dir / "graph_edges.csv", ["restaurant_id", "delivery_vertex", "observed_orders"], edges)
    write_csv(output_dir / "components.csv", list(components[0]), sorted(components, key=lambda row: (-row["vertices"], row["component_id"])))
    write_csv(output_dir / "restaurant_reachability.csv", list(restaurant_summary[0]), restaurant_summary)
    write_csv(output_dir / "reachable_deliveries.csv", list(reachable_rows[0]), reachable_rows)

    graph_summary = {
        "vertices": len(adjacency),
        "restaurants": len(restaurants),
        "delivery_points": len(locations),
        "edges": len(edge_orders),
        "components": len(components),
        "largest_component": max(components, key=lambda item: item["vertices"]),
        "selected_restaurant": chosen.removeprefix("R:"),
        "selected_component_id": membership[chosen],
        "direct_delivery_points": len(adjacency[chosen]),
        "reachable_delivery_points": len(reachable_rows),
        "definition": "An undirected edge connects a restaurant ID to a destination coordinate when at least one retained order records that route. BFS reaches destinations through shared points and other restaurant nodes; this is observed-route connectivity, not road-network access or a delivery-time guarantee.",
        "complexity": "BFS and the all-components traversal each take O(V + E) time and O(V + E) graph storage.",
    }
    (output_dir / "cleaning_report.json").write_text(json.dumps(cleaning_report, indent=2), encoding="utf-8")
    (output_dir / "graph_summary.json").write_text(json.dumps(graph_summary, indent=2), encoding="utf-8")
    return {"cleaning": cleaning_report, "graph": graph_summary}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DATASET, help="Local dataset CSV (default: data_asli/Food_Time new.csv)")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Directory for analysis files")
    parser.add_argument("--restaurant", help="Restaurant ID, e.g. CHENRES12; default is the restaurant that gains the most destinations through other restaurants")
    args = parser.parse_args()
    results = run(args.input, args.output_dir, args.restaurant)
    print(json.dumps({
        "retained_rows": results["cleaning"]["retained_rows"],
        "excluded_rows": results["cleaning"]["excluded_rows"],
        **{key: value for key, value in results["graph"].items() if key not in ("definition", "complexity")},
        "output_dir": str(args.output_dir.resolve()),
    }, indent=2))


if __name__ == "__main__":
    main()
