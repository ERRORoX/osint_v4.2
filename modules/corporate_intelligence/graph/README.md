# Graph adapter

Builds node/edge payloads for the existing shared graph store. It does not write to the graph database itself. The caller must pass the payload to the existing `merge_graph_data` function.

Company root IDs intentionally match the current Corporate Intelligence graph-import route so imported findings attach to the same company node.
