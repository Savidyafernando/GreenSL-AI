import Link from 'next/link';

export default function Header() {
  return (
    <header className="standalone-header">
      <Link href="/" className="standalone-brand">GreenSL-AI<span>Green Building Pre-Assessment for Sri Lanka</span></Link>
      <nav aria-label="Main navigation">
        <Link href="/green-assessment/projects">Projects</Link>
        <Link href="/green-assessment/projects/create">Create Project</Link>
        <Link href="/green-assessment/criteria">UDA Criteria</Link>
      </nav>
    </header>
  );
}
