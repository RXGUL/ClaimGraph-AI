
import { useEffect, useRef, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";
import "./KnowledgeGraph.css";

const COLORS = {
  Claim: "#F0A18C",
  Member: "#65B9A8",
  Provider: "#AA95E5",
  Procedure: "#86B4E9",
  Plan: "#D9B875",
  Policy: "#D59E85",
  Entity: "#B8B8B8",
};

function KnowledgeGraph() {
  const [claimId, setClaimId] = useState("CLM-00434");
  const [graphData, setGraphData] = useState({
    nodes: [],
    links: [],
  });
  const [selectedNode, setSelectedNode] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const graphRef = useRef(null);

  async function loadGraph() {
    const id = claimId.trim();

    if (!/^CLM-\d{5}$/.test(id)) {
      setError("Enter a valid claim ID, such as CLM-00434.");
      return;
    }

    setLoading(true);
    setError("");
    setSelectedNode(null);

    try {
      const response = await fetch(
        `/api/claims/${encodeURIComponent(id)}/graph`
      );

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(
          body.detail || `HTTP ${response.status}`
        );
      }

      const data = await response.json();

      setGraphData({
        nodes: data.nodes || [],
        links: data.links || [],
      });
    } catch (err) {
      setGraphData({ nodes: [], links: [] });
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (graphData.nodes.length > 0) {
      const frame = requestAnimationFrame(() => {
        graphRef.current?.zoomToFit(500, 70);
      });

      return () => cancelAnimationFrame(frame);
    }
  }, [graphData]);

  const colorFor = (type) =>
    COLORS[type] || COLORS.Entity;

  return (
    <div className="kg-page">
      <div className="kg-heading">
        <div>
          <span className="kg-eyebrow">
            CLAIMS INTELLIGENCE / GRAPH EXPLORER
          </span>
          <h1>Knowledge Graph Explorer</h1>
          <p>
            Explore claim relationships retrieved directly
            from Neo4j.
          </p>
        </div>
        <span className="kg-source">● Neo4j Graph</span>
      </div>

      <form
        className="kg-search"
        onSubmit={(event) => {
          event.preventDefault();
          loadGraph();
        }}
      >
        <div className="kg-input-group">
          <label htmlFor="kg-claim-id">Claim ID</label>
          <input
            id="kg-claim-id"
            value={claimId}
            onChange={(event) =>
              setClaimId(event.target.value)
            }
            placeholder="CLM-00434"
          />
        </div>

        <button type="submit" disabled={loading}>
          {loading ? "Loading..." : "Explore Graph →"}
        </button>
      </form>

      {error && (
        <div className="kg-error" role="alert">
          {error}
        </div>
      )}

      <div className="kg-stats">
        <div>
          <span>Nodes</span>
          <strong>{graphData.nodes.length}</strong>
        </div>
        <div>
          <span>Relationships</span>
          <strong>{graphData.links.length}</strong>
        </div>
        <div>
          <span>Claim</span>
          <strong>{claimId}</strong>
        </div>
      </div>

      <div className="kg-layout">
        <section className="kg-graph-panel">
          <div className="kg-panel-header">
            <h2>Relationship Network</h2>
            <button
              type="button"
              onClick={() =>
                graphRef.current?.zoomToFit(500, 70)
              }
            >
              Fit to Screen
            </button>
          </div>

          <div className="kg-canvas">
            {graphData.nodes.length > 0 ? (
              <ForceGraph2D
                ref={graphRef}
                graphData={graphData}
                backgroundColor="#252525"
                nodeLabel={(node) =>
                  `${node.type}: ${node.label}`
                }
                nodeColor={(node) =>
                  colorFor(node.type)
                }
                nodeRelSize={7}
                linkColor={() => "#736762"}
                linkWidth={1.5}
                linkDirectionalArrowLength={5}
                linkDirectionalArrowRelPos={1}
                linkLabel={(link) => link.type}
                cooldownTicks={100}
                onEngineStop={() =>
                  graphRef.current?.zoomToFit(500, 70)
                }
                onNodeClick={(node) =>
                  setSelectedNode(node)
                }
                nodeCanvasObject={(
                  node,
                  ctx,
                  globalScale
                ) => {
                  const label = node.label || node.type;
                  const radius = 9;

                  ctx.beginPath();
                  ctx.arc(
                    node.x,
                    node.y,
                    radius,
                    0,
                    2 * Math.PI
                  );
                  ctx.fillStyle = colorFor(node.type);
                  ctx.fill();

                  if (selectedNode?.id === node.id) {
                    ctx.strokeStyle = "#FFFFFF";
                    ctx.lineWidth = 2;
                    ctx.stroke();
                  }

                  const fontSize = Math.max(
                    11 / globalScale,
                    3
                  );

                  ctx.font = `600 ${fontSize}px Arial`;
                  ctx.textAlign = "center";
                  ctx.textBaseline = "top";
                  ctx.fillStyle = "#F7F2EF";

                  ctx.fillText(
                    label,
                    node.x,
                    node.y + radius + 4
                  );
                }}
                nodePointerAreaPaint={(
                  node,
                  color,
                  ctx
                ) => {
                  ctx.fillStyle = color;
                  ctx.beginPath();
                  ctx.arc(
                    node.x,
                    node.y,
                    12,
                    0,
                    2 * Math.PI
                  );
                  ctx.fill();
                }}
              />
            ) : (
              <div className="kg-empty">
                <div className="kg-empty-icon">◇</div>
                <h3>No graph loaded</h3>
                <p>
                  Enter a claim ID and select Explore Graph.
                </p>
              </div>
            )}
          </div>

          <div className="kg-legend">
            {Object.entries(COLORS)
              .filter(([type]) => type !== "Entity")
              .map(([type, color]) => (
                <div key={type}>
                  <span
                    className="kg-dot"
                    style={{ background: color }}
                  />
                  {type}
                </div>
              ))}
          </div>
        </section>

        <aside className="kg-details">
          <h2>Entity Details</h2>

          {selectedNode ? (
            <>
              <span className="kg-entity-type">
                {selectedNode.type}
              </span>

              <h3>{selectedNode.label}</h3>

              <div className="kg-properties">
                {Object.entries(
                  selectedNode.properties || {}
                ).map(([key, value]) => (
                  <div key={key} className="kg-property">
                    <span>
                      {key.replaceAll("_", " ")}
                    </span>
                    <strong>
                      {value === null
                        ? "Not available"
                        : typeof value === "object"
                        ? JSON.stringify(value)
                        : String(value)}
                    </strong>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="kg-select-hint">
              Select a node in the graph to inspect
              its properties.
            </div>
          )}
        </aside>
      </div>

      <p className="kg-footer-note">
        Synthetic demonstration data. Graph connections
        reflect relationships returned by Neo4j.
      </p>
    </div>
  );
}

export default KnowledgeGraph;
