import unittest

from delivery_graph import bfs, build_graph, connected_components, parse_coordinate


class CoordinateTests(unittest.TestCase):
    def test_malformed_coordinates(self):
        cases = [
            ("12.972.793", "lat", 12.972793),
            ("1.856.245", "lat", 18.56245),
            ("8.533.982", "lon", 85.33982),
            ("758.934", "lon", 75.8934),
            ("-12.913.041", "lat", 12.913041),
        ]
        for raw, axis, expected in cases:
            with self.subTest(raw=raw):
                actual, _ = parse_coordinate(raw, axis)
                self.assertAlmostEqual(actual, expected)

    def test_missing_and_invalid_coordinates(self):
        self.assertIsNone(parse_coordinate("0", "lat")[0])
        self.assertIsNone(parse_coordinate("N/A", "lon")[0])
        self.assertIsNone(parse_coordinate("55.555.555", "lat")[0])


class GraphTests(unittest.TestCase):
    def test_shared_destination_connects_restaurants(self):
        rows = [
            {"restaurant_id": "CHENRES01", "city": "CHEN", "delivery_lat": 13.0, "delivery_lon": 80.0},
            {"restaurant_id": "CHENRES02", "city": "CHEN", "delivery_lat": 13.0, "delivery_lon": 80.0},
            {"restaurant_id": "CHENRES02", "city": "CHEN", "delivery_lat": 13.1, "delivery_lon": 80.1},
            {"restaurant_id": "MUMRES01", "city": "MUM", "delivery_lat": 19.1, "delivery_lon": 72.8},
        ]
        adjacency, edges, _ = build_graph(rows)
        reached = bfs(adjacency, "R:CHENRES01")
        components, membership = connected_components(adjacency)
        self.assertEqual(reached["D:CHEN:13.100000,80.100000"], 3)
        self.assertEqual(len(components), 2)
        self.assertEqual(membership["R:CHENRES01"], membership["R:CHENRES02"])
        self.assertNotEqual(membership["R:CHENRES01"], membership["R:MUMRES01"])
        self.assertEqual(sum(edges.values()), 4)


if __name__ == "__main__":
    unittest.main()
