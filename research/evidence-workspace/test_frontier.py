"""Independent reachability oracle and adverse graph controls."""
import random
import unittest
from collections import deque

from frontier import Graph, MAX_DEPTH


def edge(ident, src, dst, kind="requires", scope="r7"):
    return (ident, scope, src, dst, kind, "ref:"+ident)


def oracle(nodes, edges, scope, seed, depth):
    eligible = [e for e in edges if e[1] == scope and e[4] in
                ("requires", "supports", "contradicts")]
    distances = {seed: 0}
    queue = deque([seed])
    while queue:
        src = queue.popleft()
        if distances[src] == depth:
            continue
        for e in eligible:
            if e[2] == src and e[3] not in distances:
                distances[e[3]] = distances[src]+1
                queue.append(e[3])
    internal = sorted(e for e in eligible if e[2] in distances and e[3] in distances)
    frontier = sorted(e for e in eligible if e[2] in distances and e[3] not in distances)
    return {"nodes": sorted(distances.items()), "edges": internal,
            "frontier": frontier, "complete": not frontier}


class GraphFrontier(unittest.TestCase):
    def test_parallel_edges_cycle_and_boundary(self):
        nodes = ["root","a","b","counter","noise"]
        edges = [edge("1","root","a"), edge("2","a","root"),
                 edge("3","a","b","supports"), edge("4","a","b","contradicts"),
                 edge("5","b","counter","contradicts"),
                 edge("6","root","noise",scope="r6"),
                 edge("7","a","noise",kind="unrelated")]
        with Graph(nodes,edges,"r7") as graph:
            for depth in (0,1,2,3,MAX_DEPTH):
                expected=oracle(nodes,edges,"r7","root",depth)
                for method in ("recursive","keyed"):
                    self.assertEqual(graph.closure("root",depth,method),expected)
            partial=graph.closure("root",2)
            self.assertFalse(partial["complete"])
            self.assertEqual([e[0] for e in partial["frontier"]],["5"])
            self.assertEqual([e[0] for e in partial["edges"]],["1","2","3","4"])
            self.assertTrue(graph.closure("root",3)["complete"])

    def test_diamond_preserves_alternative_edges_and_shortest_distance(self):
        nodes=["r","a","b","c","z"]
        edges=[edge("1","r","a"),edge("2","r","b"),edge("3","a","c"),
               edge("4","b","c"),edge("5","r","c"),edge("6","c","z")]
        with Graph(nodes,edges,"r7") as g:
            got=g.closure("r",2)
            self.assertEqual(got["nodes"],[("a",1),("b",1),("c",1),("r",0),("z",2)])
            self.assertEqual(len(got["edges"]),6)
            self.assertTrue(got["complete"])
            self.assertEqual(g.closure("r",2,"keyed"),got)

    def test_isolated_seed_is_complete_and_scope_is_exact(self):
        with Graph(["r","x"],[edge("1","r","x",scope="r6")],"r7") as g:
            self.assertEqual(g.closure("r",0),{"nodes":[("r",0)],"edges":[],"frontier":[],"complete":True})

    def test_bounded_input_and_query_surface(self):
        with Graph(["r","x"],[edge("1","r","x")],"r7") as g:
            for args in [("r",True),("r",-1),("r",MAX_DEPTH+1),("absent",1),("r",1,"unknown")]:
                with self.subTest(args=args),self.assertRaises(ValueError):
                    g.closure(*args)
        for nodes,edges in [
            (["r","r"],[]),(["r"],[edge("1","r","x")]),
            (["r"],[edge("1","r","r"),edge("1","r","r","contradicts")]),
        ]:
            with self.subTest(nodes=nodes,edges=edges),self.assertRaises(ValueError):
                Graph(nodes,edges,"r7")

    def test_seeded_multigraph_parity(self):
        rng=random.Random(160)
        nodes=[str(i) for i in range(10)]
        for trial in range(12):
            edges=[edge(str(i),rng.choice(nodes),rng.choice(nodes),
                        rng.choice(("requires","supports","contradicts","unrelated")),
                        rng.choice(("r7","r7","r6"))) for i in range(36)]
            with Graph(nodes,edges,"r7") as g:
                for depth in (0,1,3,6):
                    for method in ("recursive","keyed"):
                        with self.subTest(trial=trial,depth=depth,method=method):
                            self.assertEqual(g.closure("0",depth,method),oracle(nodes,edges,"r7","0",depth))
