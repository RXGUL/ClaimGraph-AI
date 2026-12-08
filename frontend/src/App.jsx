import PolicyIntelligence from "./PolicyIntelligence";
import KnowledgeGraph from "./KnowledgeGraph";
import ReactMarkdown from "react-markdown";
import { useState } from "react";
import "./App.css";

const titleCase = (value) =>
  String(value ?? "Unknown").replaceAll("_", " ");

const display = (value) =>
  value === null || value === undefined || value === ""
    ? "Not available"
    : String(value);

function WhatHappensNext({ result }) {
  if (!result) return null;

  const needsReview =
    result.human_review_required === true ||
    result.coverage_determination === "NOT_VERIFIED";

  return (
    <section className="panel next-steps-panel">
      <div className="panel-title">
        <span className="panel-icon">✦</span>
        <h3>What Happens Next?</h3>
      </div>

      <p className="next-steps-intro">
        {needsReview
          ? "Your claim needs additional verification before coverage can be confirmed."
          : "Review your claim details and any outstanding requirements."}
      </p>

      {needsReview ? (
        <div className="next-steps-list">
          <div className="next-step">
            <span className="next-step-number">01</span>
            <div>
              <strong>Review your claim</strong>
              <p>
                Check the procedure and insurance plan shown in
                your claim explanation.
              </p>
            </div>
          </div>

          <div className="next-step">
            <span className="next-step-number">02</span>
            <div>
              <strong>Confirm missing information</strong>
              <p>
                Eligibility, medical necessity, provider network
                and prior authorisation may need verification.
              </p>
            </div>
          </div>

          <div className="next-step">
            <span className="next-step-number">03</span>
            <div>
              <strong>Request human review</strong>
              <p>
                Contact your insurer or claims administrator
                to clarify the outstanding requirements.
              </p>
            </div>
          </div>
        </div>
      ) : (
        <p className="next-steps-intro">
          Check the reported determination and contact your
          insurer if you need clarification.
        </p>
      )}

      <div className="next-steps-note">
        This is guidance based on the available synthetic
        investigation report, not a final coverage decision.
      </div>
    </section>
  );
}
function App() {
  const [claimEvidence, setClaimEvidence] = useState(null);
  const [evidenceError, setEvidenceError] = useState("");
  const [page, setPage] = useState("claims");
  const [mode, setMode] = useState("analyst");
  const [claimId, setClaimId] = useState("CLM-00434");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [aiExplanation, setAiExplanation] = useState("");
  const [aiError, setAiError] = useState("");
  const [patientExplanation, setPatientExplanation] = useState("");
  const [patientError, setPatientError] = useState("");


async function investigate() {
  const id = claimId.trim();

  if (!id) {
    setError("Please enter a claim ID.");
    return;
  }

  setLoading(true);
  setError("");
  setResult(null);
  setAiExplanation("");
  setAiError("");
  setPatientExplanation("");
  setPatientError("");
  setClaimEvidence(null);
  setEvidenceError("");

  try {
    // Both views need the structured investigation report.
    const response = await fetch(
      `/api/claims/${encodeURIComponent(id)}/investigation`
    );

    if (!response.ok) {
      let detail = `HTTP ${response.status}`;

      try {
        const body = await response.json();

        if (typeof body.detail === "string") {
          detail = body.detail;
        }
      } catch {
        // Retain the HTTP status if JSON is unavailable.
      }

      throw new Error(detail);
    }

    const data = await response.json();

    if (data.claim_id !== id) {
      throw new Error("Investigation claim ID mismatch.");
    }

    setResult(data);

    // Retrieve claim-level evidence for both views.
    try {
      const evidenceResponse = await fetch(
        `/api/claims/${encodeURIComponent(id)}/evidence`
      );

      if (!evidenceResponse.ok) {
        throw new Error(
          `Evidence unavailable (HTTP ${evidenceResponse.status}).`
        );
      }

      const evidenceData = await evidenceResponse.json();

      if (evidenceData.claim_id !== id) {
        throw new Error("Evidence claim ID mismatch.");
      }

      setClaimEvidence(evidenceData);
    } catch (evidenceErr) {
      setClaimEvidence(null);
      setEvidenceError(
        evidenceErr instanceof Error
          ? evidenceErr.message
          : "Evidence unavailable."
      );
    }

    // Analyst View: validated technical explanation.
    if (mode === "analyst") {
      try {
        const aiResponse = await fetch(
          `/api/claims/${encodeURIComponent(id)}/explanation`
        );

        if (!aiResponse.ok) {
          throw new Error(
            `AI explanation unavailable (HTTP ${aiResponse.status}).`
          );
        }

        const aiData = await aiResponse.json();

        if (
          aiData.validation === "PASSED" &&
          aiData.claim_id === id &&
          aiData.coverage_determination ===
            data.coverage_determination &&
          aiData.human_review_required ===
            data.human_review_required
        ) {
          setAiExplanation(aiData.ai_explanation || "");
        } else {
          setAiError("AI explanation validation mismatch.");
        }
      } catch (aiErr) {
        setAiError(
          aiErr instanceof Error
            ? aiErr.message
            : "AI explanation unavailable."
        );
      }
    }

    // Patient View: validated plain-language explanation.
    if (mode === "patient") {
      try {
        const patientResponse = await fetch(
          `/api/claims/${encodeURIComponent(id)}/patient-explanation`
        );

        if (!patientResponse.ok) {
          throw new Error(
            `Patient explanation unavailable (HTTP ${patientResponse.status}).`
          );
        }

        const patientData = await patientResponse.json();

        if (
          patientData.validation === "PASSED" &&
          patientData.claim_id === id &&
          patientData.coverage_determination ===
            data.coverage_determination &&
          patientData.human_review_required ===
            data.human_review_required
        ) {
          setPatientExplanation(
            patientData.patient_explanation || ""
          );
        } else {
          setPatientError(
            "Patient explanation validation mismatch."
          );
        }
      } catch (patientErr) {
        setPatientError(
          patientErr instanceof Error
            ? patientErr.message
            : "Patient explanation unavailable."
        );
      }
    }
  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Unable to retrieve claim."
    );
  } finally {
    setLoading(false);
  }
}


  function switchMode(nextMode) {
    if (mode === nextMode) return;

    setMode(nextMode);
    setResult(null);
    setError("");
  }

  const analyst = mode === "analyst";

  const claim = result?.claim ?? {};
  const policy = result?.policy_evidence ?? {};

  const evidence = Array.isArray(policy.evidence)
    ? policy.evidence
    : [];

  const sufficiency = result?.evidence_sufficiency ?? {};

  const missing = Array.isArray(sufficiency.missing_evidence)
    ? sufficiency.missing_evidence
    : [];

  const determination =
    result?.coverage_determination ?? "NOT_VERIFIED";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-mark">
          <span className="brand-symbol">✳</span>

          <div>
            <strong>
              ClaimGraph <em>AI</em>
            </strong>
            <small>Healthcare Intelligence</small>
          </div>
        </div>

        <div className="nav-heading">WORKSPACE</div>

        <div className="nav-item selected">
          ▦ <span>Claims Dashboard</span>
        </div>

        <div
  className={`nav-item ${page === "policy" ? "selected" : ""}`}
  onClick={() => setPage("policy")}
  role="button"
  tabIndex={0}
  onKeyDown={(e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setPage("policy");
    }
  }}
>
  ◇ <span>Policy Intelligence</span>
</div>

        <div
  className={`nav-item ${page === "graph" ? "selected" : ""}`}
  onClick={() => setPage("graph")}
  role="button"
  tabIndex={0}
  onKeyDown={(e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setPage("graph");
    }
  }}
>
  ◇ <span>Knowledge Graph</span>
</div>
        <div className="sidebar-note">
          <span className="online-dot" />
          Local development
          <br />
          <small>
            Connected to your FastAPI service through Vite
          </small>
        </div>
      </aside>

      <div className="main-area">

{page === "graph" ? (
  <KnowledgeGraph claimId={claimId} />
) : page === "policy" ? (
  <PolicyIntelligence claimId={claimId} />
) : (

  <>
      <header className="topbar">
          <div>
            <span className="eyebrow">
              KNOWLEDGE GRAPH RAG PLATFORM
            </span>

            <h1>
              ClaimGraph <span>AI</span>
            </h1>

            <p>
              Evidence-grounded healthcare claims intelligence
            </p>
          </div>

          <div className="topbar-pill">
            <span className="online-dot" />
            Development
          </div>
        </header>

        <main className="content">
          <div className="page-intro">
            <div>
              <span className="eyebrow">
                CLAIMS INTELLIGENCE / WORKSPACE
              </span>

              <h2>
                {analyst
                  ? "Claims Investigation"
                  : "Your Claim, Explained"}
              </h2>

              <p>
                {analyst
                  ? "Explore policy evidence, claim context and verification requirements."
                  : "Understand what your claim says and what happens next."}
              </p>
            </div>

            <div
              className="mode-switch"
              aria-label="Select view"
            >
              <button
                type="button"
                className={analyst ? "active" : ""}
                onClick={() => switchMode("analyst")}
              >
                ▤ Analyst View
              </button>

              <button
                type="button"
                className={!analyst ? "active" : ""}
                onClick={() => switchMode("patient")}
              >
                ♙ Patient View
              </button>
            </div>
          </div>

          <section className="panel search-panel">
            <div className="search-heading">
              <div className="search-icon">⌕</div>

              <div>
                <span className="eyebrow">
                  CLAIM LOOKUP
                </span>

                <h3>
                  {analyst
                    ? "Investigation Workspace"
                    : "Find Your Claim"}
                </h3>

                <p>
                  {analyst
                    ? "Retrieve an existing structured investigation report."
                    : "Retrieve a plain-English explanation of your claim."}
                </p>
              </div>
            </div>

            <form
              className="search-form"
              onSubmit={(event) => {
                event.preventDefault();
                investigate();
              }}
            >
              <label htmlFor="claim-id">
                Claim ID
              </label>

              <div className="search-controls">
                <input
                  id="claim-id"
                  value={claimId}
                  onChange={(event) =>
                    setClaimId(event.target.value)
                  }
                  placeholder="e.g. CLM-00434"
                  autoComplete="off"
                />

                <button
                  type="submit"
                  disabled={loading}
                >
                  {loading
                    ? "Retrieving…"
                    : analyst
                    ? "Investigate →"
                    : "Explain Claim →"}
                </button>
              </div>

              <small>
                Try the existing synthetic claim{" "}
                 <b>CLM-00434</b>. The investigation runs
                against the available synthetic claim and policy data.
              </small>
            </form>
          </section>

          {error && (
            <div
              className="error-banner"
              role="alert"
            >
              Unable to load claim: {error}
            </div>
          )}

          {!result && !loading && (
            <section className="panel empty-panel">
              <div className="empty-icon">▤</div>

              <h3>
                {analyst
                  ? "Investigation results will appear here"
                  : "Your claim explanation will appear here"}
              </h3>

              <p>
                Enter a claim ID above and select{" "}
                {analyst
                  ? "Investigate"
                  : "Explain Claim"}.
              </p>
            </section>
          )}

          {loading && (
            <section className="panel empty-panel">
              <div className="spinner" />

              <h3>Retrieving claim information</h3>

              <p>
                Waiting for your FastAPI service…
              </p>
            </section>
          )}

          {result && analyst && (
            <>
              <div className="metrics-grid">
                <div className="metric-card">
                  <span>CLAIM ID</span>

                  <strong>
                    {display(
                      result.claim_id || claimId
                    )}
                  </strong>

                  <small>Investigation report</small>
                </div>

                <div className="metric-card">
                  <span>COVERAGE STATUS</span>

                  <strong className="coral-text">
                    {titleCase(determination)}
                  </strong>

                  <small>
                    Preserved determination
                  </small>
                </div>

                <div className="metric-card">
                  <span>POLICY EVIDENCE</span>

                  <strong>{evidence.length}</strong>

                  <small>
                    {display(policy.direct ?? 0)} direct
                    {" · "}
                    {display(policy.supporting ?? 0)} supporting
                  </small>
                </div>

                <div className="metric-card">
                  <span>HUMAN REVIEW</span>

                  <strong className="coral-text">
                    {result.human_review_required
                      ? "Required"
                      : "Not flagged"}
                  </strong>

                  <small>
                    Based on available evidence
                  </small>
                </div>
              </div>

              <div className="detail-grid">
                <section className="panel">
                  <div className="panel-title">
                    <span className="panel-icon">
                      ▤
                    </span>

                    <h3>Claim Overview</h3>
                  </div>

                  <dl className="details">
                    <div>
                      <dt>Claim ID</dt>
                      <dd>
                        {display(
                          result.claim_id || claimId
                        )}
                      </dd>
                    </div>

                    <div>
                      <dt>Procedure</dt>
                      <dd>
                        {display(claim.procedure)}
                      </dd>
                    </div>

                    <div>
                      <dt>Plan ID</dt>
                      <dd>
                        {display(claim.plan_id)}
                      </dd>
                    </div>

                    <div>
                      <dt>Coverage</dt>
                      <dd className="coral-text">
                        {titleCase(determination)}
                      </dd>
                    </div>

                    <div>
                      <dt>Human review</dt>
                      <dd>
                        {result.human_review_required
                          ? "Yes"
                          : "No"}
                      </dd>
                    </div>
                  </dl>
                </section>

                <section className="panel">
                  <div className="panel-title">
                    <span className="panel-icon">
                      ◈
                    </span>

                    <h3>Policy Evidence</h3>
                  </div>

                  <div className="policy-list">
                    {evidence.length ? (
                      evidence.map((item, index) => (
                        <article
                          className="policy-row"
                          key={`${
                            item.document_id ?? "policy"
                          }-${
                            item.chunk_id ?? index
                          }`}
                        >
                          <div>
                            <strong>
                              {display(
                                item.title ||
                                item.document_id
                              )}
                            </strong>

                            <small>
                              {display(
                                item.document_id
                              )}
                              {" · "}
                              {display(
                                item.chunk_id
                              )}
                            </small>

                            <small>
                              Similarity:{" "}
                              {typeof item.similarity ===
                              "number"
                                ? item.similarity.toFixed(3)
                                : "N/A"}
                              {" · "}
                              Effective:{" "}
                              {display(
                                item.effective_date
                              )}
                            </small>
                          </div>

                          <span className="tag">
                            {display(
                              item.classification ||
                              item.structured_category
                            )}
                          </span>
                        </article>
                      ))
                    ) : (
                      <p className="muted">
                        No policy evidence returned.
                      </p>
                    )}
                  </div>
                </section>
              </div>

              <div className="detail-grid">
                <section className="panel">
                  <div className="panel-title">
                    <span className="panel-icon">
                      ⚑
                    </span>

                    <h3>Evidence Sufficiency</h3>
                  </div>

                  <div className="status-line">
                    Status

                    <span className="status-tag">
                      {titleCase(
                        sufficiency.status
                      )}
                    </span>
                  </div>

                  <h4>Missing verification</h4>

                  {missing.length ? (
                    <ul className="missing-list">
                      {missing.map((item, index) => (
                        <li key={index}>
                          {typeof item === "string"
                            ? titleCase(item)
                            : titleCase(
                                item.name ||
                                item.type ||
                                item.key ||
                                JSON.stringify(item)
                              )}
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted">
                      No missing-evidence list returned.
                    </p>
                  )}
                </section>
{/* CLAIM EVIDENCE VERIFICATION */}
<section className="panel">
  <div className="panel-title">
    <span className="panel-icon">✓</span>
    <h3>Claim Evidence Verification</h3>
  </div>

  {claimEvidence ? (
    <>
      <div className="status-line">
        Overall verification
        <span className="status-tag">
          {claimEvidence.all_evidence_verified
            ? "All evidence verified"
            : "Verification incomplete"}
        </span>
      </div>

      <ul className="missing-list">
        {[
          "member_eligibility",
          "medical_necessity",
          "provider_network",
          "prior_authorisation",
        ].map((check) => {
          const record = claimEvidence.checks?.[check];
          const status = record?.status || "MISSING";

          return (
            <li key={check}>
              <strong>{titleCase(check)}</strong>
              {" — "}
              <span
                style={{
                  color:
                    status === "VERIFIED"
                      ? "#65c99a"
                      : status === "MISSING"
                        ? "#e7ad79"
                        : "#e58a8a",
                }}
              >
                {status}
              </span>
            </li>
          );
        })}
      </ul>

      <p className="muted">
        Verification status is based on stored synthetic
        claim-level evidence, not a coverage decision.
      </p>
    </>
  ) : (
    <p className="muted">
      {evidenceError ||
        "No claim-level evidence has been loaded."}
    </p>
  )}
</section>
                <section className="panel">
                  <div className="panel-title">
                    <span className="panel-icon">
                      ✧
                    </span>

                    <h3>Next Action</h3>
                  </div>

                  <div className="review-card">
                    <strong>
                      {result.human_review_required
                        ? "Human review required"
                        : "Review status not flagged"}
                    </strong>

                    <p>
                      {result.human_review_required
                        ? "Coverage has not been verified. Check outstanding eligibility, medical necessity, provider-network and authorisation evidence before making a determination."
                        : "Consult the structured report before making any coverage decision."}
                    </p>
                  </div>
                </section>
                           </div>

              <section className="panel">
                <div className="panel-title">
                  <span className="panel-icon">✧</span>
                  <h3>AI Investigation Explanation</h3>
                </div>

                {aiExplanation ? (
                  <>
                    <div className="explanation-text">
                      <ReactMarkdown>
                        {aiExplanation}
                      </ReactMarkdown>
                    </div>

                    <div className="disclaimer">
                      AI-generated explanation validated against
                      the structured investigation. It does not
                      approve or deny insurance coverage.
                    </div>
                  </>
                ) : (
                  <p className="muted">
                    {aiError ||
                      "No validated AI explanation is available."}
                  </p>
                )}
              </section>
            </>
          )}

          {result && !analyst && (
  <div className="patient-layout patient-grid">

    <div className="patient-left-column">

      {/* COMPACT CLAIM STATUS */}
      <section className="panel patient-status-panel">
        <div className="panel-title">
          <span className="panel-icon">♡</span>
          <h3>Your Claim Status</h3>
        </div>

        <span className="eyebrow">
          CLAIM {display(result.claim_id || claimId)}
        </span>

        <div className="patient-status">
          {titleCase(determination)}
        </div>

        <p className="muted">
          {result.human_review_required
            ? "A person needs to review your claim before its coverage can be confirmed."
            : "See the explanation for your claim details."}
        </p>
      </section>

      {/* WHAT HAPPENS NEXT */}
      <WhatHappensNext result={result} />

    </div>

    {/* AI EXPLANATION */}
    <section className="panel patient-explanation-panel">
      <div className="panel-title">
        <span className="panel-icon">✧</span>
        <h3>AI-Powered Explanation</h3>
      </div>

      <div className="explanation-text">
        <ReactMarkdown>
          {patientExplanation || "No explanation is available."}
        </ReactMarkdown>
      </div>

      <div className="disclaimer">
        This explanation describes the existing synthetic
        investigation. It does not approve or deny
        insurance coverage.
      </div>
    </section>
  </div>
)}
        </main>

        <footer>
          ClaimGraph AI · Knowledge Graph RAG ·
          Synthetic demonstration data
        </footer>
      </>
    )}
  </div>
</div>
  );
}

export default App;