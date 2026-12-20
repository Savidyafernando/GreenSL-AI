"use client";

import Link from "next/link";

const workflowCards = [
  {
    title: "Projects",
    text: "Create or open a design-stage assessment project and manage uploaded evidence documents.",
    href: "/green-assessment/projects",
    action: "Open Projects",
  },
  {
    title: "Create Project",
    text: "Start a new UDA Blue Green Sri Lanka pre-assessment record for a building project.",
    href: "/green-assessment/projects/create",
    action: "Create Project",
  },
  {
    title: "UDA Criteria",
    text: "Review the Green Building Certification Pre-Assessment criteria and scoring structure.",
    href: "/green-assessment/criteria",
    action: "View Criteria",
  },
];

export default function GreenAssessmentPage() {
  return (
    <main className="page-shell">
      <section className="standalone-intro">
        <span className="standalone-identity">UDA BLUE GREEN SRI LANKA</span>
        <h1>GreenSL-AI</h1>
        <p>AI-Assisted Green Building Certification Pre-Assessment System for Sri Lanka</p>
        <p>Upload building reports, review document evidence and proposed scores, and explore practical improvements using the UDA guidelines.</p>
        <div className="intro-actions">
          <Link className="button primary" href="/green-assessment/projects">View Projects</Link>
          <Link className="button" href="/green-assessment/projects/create">Create Project</Link>
        </div>
      </section>

      <section className="card-grid three-column">
        {workflowCards.map((card) => (
          <article className="feature-card" key={card.href}>
            <h2>{card.title}</h2>
            <p>{card.text}</p>
            <Link className="button" href={card.href}>{card.action}</Link>
          </article>
        ))}
      </section>

      <section className="notice" role="note">
        This is a preliminary assessment and is not an official UDA certification.
      </section>
    </main>
  );
}
