import { useEffect, useRef, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";
import "./KnowledgeGraph.css";

const NODE_COLOURS = {
  Claim: "#f09a83",
  Member: "#60a5fa",
  Provider: "#34d399",
  Procedure: "#c4b5fd",
  Plan: "#fbbf24",
};

export default function KnowledgeGraph({ claimId }) {
  const graphRef = useRef(null);
  const containerRef = useRef(null);

  const [graph, setGraph] = useState({
    nodes: [],
    links: [],
  });

  const [selectedNode, setSelectedNode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dimensions, setDimensions] = useState({
    width: 900,
    height: 520,
  });

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const observer = new ResizeObserver((entries) => {
      const width = entries[0].contentRect.width;

      if (width > 0) {
        setDimensions({
          width: Math.floor(width),
          height: 520,
        });
      }
    });

    observer.observe(container);

    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!claimId) {
      setGraph({ nodes: [], links: [] });
      setLoading(false);
      return;
    }

    const controller = new AbortController();

    async function loadGraph() {
      setLoading(true);
      setError("");
      setSelectedNode(null);

      try {
        const response = await fetch(
          `/api/claims/${encodeURIComponent(claimId)}/graph`,
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error(
            `Graph request failed: HTTP ${response.status}`
          );
        }

        const data = await response.json();

        if (!controller.signal.aborted) {
          setGraph({
            nodes: data.nodes || [],
            links: data.links || [],
          });
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadGraph();

    return () => controller.abort();
  }, [claimId]);

  function centreGraph() {
    graphRef.current?.zoomToFit(500, 90);
  }

  function drawNode(node, ctx, globalScale) {
    const radius = node.type === "Claim" ? 10 : 8;
    const colour = NODE_COLOURS[node.type] || "#ffffff";

    ctx.beginPath();
    ctx.arc(node.x, node.y, radius, 0, Math.PI * 2);
    ctx.fillStyle = colour;
    ctx.fill();

    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#ffffff";
    ctx.stroke();

    const fontSize = Math.max(7 / globalScale, 2.5);
    ctx.font = `600 ${fontSize}px Arial`;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    ctx.fillStyle = "#ffffff";

    ctx.fillText(
      String(node.label || node.type || "Unknown"),
      node.x,
      node.y + radius + 5
    );
  }

  function drawRelationship(link, ctx, globalScale) {
    const source = link.source;
    const target = link.target;

    if (
      typeof source !== "object" ||
      typeof target !== "object"
    ) {
      return;
    }

    if (
      !Number.isFinite(source.x) ||
      !Number.isFinite(target.x)
    ) {
      return;
    }

    const x = (source.x + target.x) / 2;
    const y = (source.y + target.y) / 2;

    const fontSize = Math.max(6 / globalScale, 2);

    ctx.font = `${fontSize}px Arial`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#b9b1ad";

    ctx.fillText(
      String(link.type || ""),
      x,
      y - 12
    );
  }

  return (
    <div className="kg-page">
      <div className="kg-header">
        <div>
          <span className="kg-eyebrow">
            CLAIMGRAPH AI / KNOWLEDGE GRAPH
          </span>

          <h1>Knowledge Graph Visualisation</h1>

          <p>
            Explore the entities and relationships behind
            claim <strong>{claimId}</strong>.
          </p>
        </div>

        <button
          className="kg-button"
          onClick={centreGraph}
          disabled={loading || graph.nodes.length === 0}
        >
          Centre Graph
        </button>
      </div>

      {loading && (
        <div className="kg-message">
          Loading knowledge graph...
        </div>
      )}

      {error && (
        <div className="kg-error">
          {error}
        </div>
      )}

      {!loading && !error && graph.nodes.length === 0 && (
        <div className="kg-message">
          No graph data found for this claim.
        </div>
      )}

      {!loading && !error && graph.nodes.length > 0 && (
        <>
          <div className="kg-stats">
  <div className="kg-stat">
    <span className="kg-stat-label">Nodes</span>
    <strong className="kg-stat-value">{graph.nodes.length}</strong>
  </div>

  <div className="kg-stat">
    <span className="kg-stat-label">Relationships</span>
    <strong className="kg-stat-value">{graph.links.length}</strong>
  </div>

  <div className="kg-stat">
    <span className="kg-stat-label">Claim</span>
    <strong className="kg-stat-value">{claimId}</strong>
  </div>
</div>

          <div className="kg-layout">
            <div className="kg-graph-panel">
              <div className="kg-panel-heading">
                <h3>Claim Relationship Network</h3>
                <span>Interactive graph</span>
              </div>

              <div ref={containerRef} className="kg-canvas">
                <ForceGraph2D
                  ref={graphRef}
                  graphData={graph}
                  width={dimensions.width}
                  height={dimensions.height}
                  backgroundColor="#242424"
                  nodeCanvasObject={drawNode}
                  nodeCanvasObjectMode={() => "replace"}
                  nodePointerAreaPaint={(node, color, ctx) => {
                    ctx.fillStyle = color;
                    ctx.beginPath();
                    ctx.arc(
                      node.x,
                      node.y,
                      12,
                      0,
                      Math.PI * 2
                    );
                    ctx.fill();
                  }}
                  nodeLabel={(node) =>
                    `${node.type}: ${node.label}`
                  }
                  linkColor={() => "#777777"}
                  linkWidth={1.5}
                  linkDirectionalArrowLength={5}
                  linkDirectionalArrowRelPos={0.85}
                  linkCanvasObjectMode={() => "after"}
                  linkCanvasObject={drawRelationship}
                  onNodeClick={(node) => {
                    setSelectedNode(node);
                  }}
                  onEngineStop={() => {
                    graphRef.current?.zoomToFit(400, 140);
                  }}
                  cooldownTicks={80}
                  enableNodeDrag={true}
                />
              </div>

              <div className="kg-legend">
                {Object.entries(NODE_COLOURS).map(
                  ([type, colour]) => (
                    <div key={type}>
                      <span
                        className="kg-legend-dot"
                        style={{ backgroundColor: colour }}
                      />
                      {type}
                    </div>
                  )
                )}
              </div>
            </div>

            <aside className="kg-details">
              <div className="kg-panel-heading">
                <h3>Node Details</h3>
              </div>

              {selectedNode ? (
                <>
                  <span className="kg-node-type">
                    {selectedNode.type}
                  </span>

                  <h2>{selectedNode.label}</h2>

                  <div className="kg-properties">
                    {Object.entries(
                      selectedNode.properties || {}
                    ).map(([key, value]) => (
                      <div key={key} className="kg-property">
                        <span>
                          {key.replaceAll("_", " ")}
                        </span>

                        <strong>
                        
{value === null || value === undefined
  ? "Not available"
  : typeof value === "object" &&
      Number.isInteger(value._Date__ordinal)
    ? new Date(
        (value._Date__ordinal - 719163) * 86400000
      ).toLocaleDateString("en-AU", {
        day: "numeric",
        month: "long",
        year: "numeric",
        timeZone: "UTC",
      })
    : typeof value === "object"
      ? JSON.stringify(value)
      : String(value)}
  
                        </strong>
                      </div>
                    ))}
                  </div>
                </>
              ) : (
                <div className="kg-empty-details">
                  Select a node to inspect its properties.
                </div>
              )}
            </aside>
          </div>
        </>
      )}
    </div>
  );
}
