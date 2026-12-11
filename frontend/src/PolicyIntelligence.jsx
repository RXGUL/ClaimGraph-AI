import { useEffect, useState } from "react";
import "./PolicyIntelligence.css";

const formatLabel = (value) =>
  String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

function getPolicyCategory(policy) {
  const category = policy.structured_category;

  if (category === "DIRECT") {
    return { label: "Direct Evidence", style: "direct" };
  }

  if (category === "SUPPORTING") {
    return { label: "Supporting Evidence", style: "supporting" };
  }

  return { label: "Other Evidence", style: "other" };
}

export default function PolicyIntelligence({ claimId }) {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!claimId) {
      setReport(null);
      setLoading(false);
      setError("");
      return;
    }

    const controller = new AbortController();

    async function loadPolicies() {
      setLoading(true);
      setError("");
      setReport(null);

      try {
        const response = await fetch(
          `/api/claims/${encodeURIComponent(claimId)}/investigation`,
          { signal: controller.signal }
        );

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        if (!controller.signal.aborted) {
          setReport(data);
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

    loadPolicies();

    return () => controller.abort();
  }, [claimId]);

  const evidence = report?.policy_evidence?.evidence || [];
  const missing =
    report?.evidence_sufficiency?.missing_evidence || [];
  const verified =
    report?.evidence_sufficiency?.verified_evidence || [];

  
const counts = {
  direct: evidence.filter(
    (policy) => policy.structured_category === "DIRECT"
  ).length,
  supporting: evidence.filter(
    (policy) => policy.structured_category === "SUPPORTING"
  ).length,
  other: evidence.filter(
    (policy) =>
      !["DIRECT", "SUPPORTING"].includes(
        policy.structured_category
      )
  ).length,
};


  return (
    <div className="pi-page">
      <header className="pi-header">
        <div>
          <span className="pi-eyebrow">
            CLAIMGRAPH AI / POLICY INTELLIGENCE
          </span>

          <h1>Policy Intelligence</h1>

          <p>
            Explore policy evidence, applicability and
            outstanding verification requirements for claim{" "}
            <strong>{claimId}</strong>.
          </p>
        </div>

        {report && (
          <span className="pi-claim-tag">{claimId}</span>
        )}
      </header>

      {loading && (
        <div className="pi-message">
          Loading policy investigation...
        </div>
      )}

      {error && (
        <div className="pi-error" role="alert">
          Unable to retrieve policy evidence: {error}
        </div>
      )}

      {!loading && !error && report && (
        <>
          <section className="pi-stats">
            <div className="pi-stat">
              <span>Direct Evidence</span>
              <strong>{counts.direct ?? 0}</strong>
              <small>Procedure-specific relevance</small>
            </div>

            <div className="pi-stat">
              <span>Supporting Evidence</span>
              <strong>{counts.supporting ?? 0}</strong>
              <small>Additional policy context</small>
            </div>

            <div className="pi-stat">
              <span>Other Evidence</span>
              <strong>{counts.other ?? 0}</strong>
              <small>Not directly relevant</small>
            </div>

            <div className="pi-stat">
              <span>Evidence Gaps</span>
              <strong>{missing.length}</strong>
              <small>Outstanding verification items</small>
            </div>
          </section>

          <div className="pi-layout">
            <section className="pi-evidence-panel">
              <div className="pi-panel-header">
                <div>
                  <h2>Retrieved Policy Evidence</h2>
                  <p>
                    Evidence retrieved from the policy
                    knowledge base and classified for relevance.
                  </p>
                </div>

                <span className="pi-count">
                  {evidence.length} documents
                </span>
              </div>

              <div className="pi-evidence-list">
                {evidence.length === 0 && (
                  <p className="pi-empty">
                    No policy evidence was retrieved.
                  </p>
                )}

                {evidence.map((policy) => {
                  const category = getPolicyCategory(policy);

                  return (
                    <article
                      className="pi-policy-card"
                      key={policy.chunk_id}
                    >
                      <div className="pi-policy-top">
                        <div>
                          <span className="pi-document-id">
                            {policy.document_id}
                          </span>

                          <h3>{policy.title}</h3>
                        </div>

                        <span
                          className={`pi-badge pi-${category.style}`}
                        >
                          {category.label}
                        </span>
                      </div>

                      <p className="pi-classification">
                        {policy.classification}
                      </p>

                      <div className="pi-policy-meta">
                        <div>
                          <span>Semantic Similarity</span>
                          <strong>
                            {typeof policy.similarity === "number"
                              ? `${(policy.similarity * 100).toFixed(1)}%`
                              : "Unavailable"}
                          </strong>
                        </div>

                        <div>
                          <span>Effective Date</span>
                          <strong>
                            {policy.effective_date || "Unverified"}
                          </strong>
                        </div>

                        <div>
                          <span>Plan Match</span>
                          <strong>
                            {policy.plan_match ? "Matched" : "Not matched"}
                          </strong>
                        </div>

                        <div>
                          <span>Date Verification</span>
                          <strong>
                            {policy.date_match ? "Verified" : "Unverified"}
                          </strong>
                        </div>
                      </div>

                      <details className="pi-details">
                        <summary>View policy evidence</summary>

                        <div className="pi-policy-text">
                          {policy.policy_text}
                        </div>

                        {policy.reasons?.length > 0 && (
                          <div className="pi-reasons">
                            <h4>Validation Notes</h4>

                            {policy.reasons.map((reason, index) => (
                              <p key={index}>{reason}</p>
                            ))}
                          </div>
                        )}

                        <div className="pi-chunk">
                          Source chunk: {policy.chunk_id}
                        </div>
                      </details>
                    </article>
                  );
                })}
              </div>
            </section>

            <aside className="pi-sidebar">
              <section className="pi-side-card">
                <div className="pi-side-heading">
                  <h2>Coverage Assessment</h2>
                  <span className="pi-review-badge">
                    {report.human_review_required
                      ? "Human Review"
                      : "Review Not Flagged"}
                  </span>
                </div>

                <span className="pi-side-label">
                  CURRENT DETERMINATION
                </span>

                <strong className="pi-determination">
                  {formatLabel(report.coverage_determination)}
                </strong>

                <p>
                  Policy relevance alone does not establish
                  coverage. Required evidence must be verified
                  before a determination can be confirmed.
                </p>
              </section>

              <section className="pi-side-card">
                <div className="pi-side-heading">
                  <h2>Evidence Gaps</h2>
                  <span className="pi-count">{missing.length}</span>
                </div>

                {missing.length > 0 ? (
                  <div className="pi-gap-list">
                    {missing.map((item) => (
                      <div className="pi-gap-item" key={item}>
                        <span className="pi-gap-dot" />
                        <span>{formatLabel(item)}</span>
                        <strong>Pending</strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p>No missing evidence recorded.</p>
                )}
              </section>

              <section className="pi-side-card">
                <div className="pi-side-heading">
                  <h2>Verified Evidence</h2>
                  <span className="pi-count">{verified.length}</span>
                </div>

                {verified.length > 0 ? (
                  <div className="pi-gap-list">
                    {verified.map((item) => (
                      <div className="pi-gap-item" key={item}>
                        <span className="pi-verified-dot" />
                        <span>{formatLabel(item)}</span>
                        <strong>Verified</strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p>
                    No claim-level evidence has been
                    independently verified.
                  </p>
                )}
              </section>
            </aside>
          </div>
        </>
      )}
    </div>
  );
}
