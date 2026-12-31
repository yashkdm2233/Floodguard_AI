import networkx as nx

class RoadService:
    def __init__(self):
        self.graph=nx.Graph()
        roads=[
            ("Western Express Highway","Andheri East",4),
            ("Andheri East","Saki Naka",3),
            ("Saki Naka","Ghatkopar",4),
            ("Ghatkopar","Chembur",5),
            ("Chembur","Kurla",3),
            ("Kurla","Sion",4),
            ("Sion","Dadar",5),
            ("Dadar","Mumbai Central",4),
            ("Western Express Highway","Santacruz",4),
            ("Santacruz","Bandra",3),
            ("Bandra","Dadar",6),
            ("Matunga","Dadar",3),
            ("Matunga","Sion",4),
            ("Eastern Express Highway","Sion",4),
            ("Eastern Express Highway","Chembur",5),
            ("Eastern Express Highway","Ghatkopar",6),
            ("LBS Marg","Kurla",3),
            ("LBS Marg","Ghatkopar",4),
        ]
        for a,b,w in roads:self.graph.add_edge(a,b,weight=w)

    def impact(self,road_id,destination):
        road=road_id
        if road not in self.graph:
            for node in self.graph.nodes:
                if node.lower()==road.lower():
                    road=node; break
        if road not in self.graph:
            return {"affected_road":road_id,"connected_roads":[],"impact_chain":[],"nodes":[{"id":n,"label":n} for n in self.graph.nodes],
                    "edges":[{"source":a,"target":b,"weight":d["weight"]} for a,b,d in self.graph.edges(data=True)],
                    "alternative_route":[],"warning":"Demonstration road network. Routes are not verified for live safety."}
        connected=list(self.graph.neighbors(road))
        impact=[road]+connected
        alt=[]
        possible=[n for n in self.graph.nodes if n not in impact]
        if possible:
            candidates=[]
            for candidate in possible:
                if nx.has_path(self.graph,candidate,destination):
                    candidates.append((nx.shortest_path_length(self.graph,candidate,destination,weight="weight"),candidate))
            if candidates:
                best=min(candidates)[1]
                alt=nx.shortest_path(self.graph,best,destination,weight="weight")
        return {"affected_road":road,"connected_roads":connected,"impact_chain":impact,
                "nodes":[{"id":n,"label":n,"impacted":n in impact} for n in self.graph.nodes],
                "edges":[{"source":a,"target":b,"weight":d["weight"],"impacted":a in impact and b in impact} for a,b,d in self.graph.edges(data=True)],
                "alternative_route":alt,"warning":"Demonstration road network. Routes are not verified for live safety."}
