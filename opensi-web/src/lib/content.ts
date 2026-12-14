export const CASES = [
  { title: "Airline chatbot gave wrong refund advice", year: "2024", tag: "Hallucination · deployment", body: "A customer relied on a chatbot’s incorrect statement about bereavement fares. A Canadian tribunal held the airline responsible for what its chatbot said.", source: "Tribunal decision, Moffatt v. Air Canada" },
  { title: "Lawyers filed invented court cases", year: "2023", tag: "Hallucination · over-reliance", body: "Lawyers in New York submitted a brief citing cases that a chatbot had made up. The court sanctioned them.", source: "Court record, Mata v. Avianca" },
  { title: "Helpline chatbot gave harmful advice", year: "2023", tag: "Healthcare · harmful output", body: "A chatbot offered by an eating-disorder organisation reportedly gave weight-loss tips to people seeking help, and was taken offline.", source: "News reporting" },
  { title: "Hiring tool downgraded women’s résumés", year: "2018", tag: "Bias · discrimination", body: "An experimental recruiting tool learned from past hiring data and penalised résumés mentioning women’s activities. It was abandoned.", source: "Reuters reporting" },
  { title: "Benefits fraud scoring in the Netherlands", year: "2021", tag: "Discrimination · governance", body: "Automated risk scoring and related practices wrongly accused thousands of families of childcare-benefit fraud. Use of nationality was found unlawful and the government resigned.", source: "Dutch official inquiries and regulator findings" },
  { title: "Hospital risk algorithm under-served Black patients", year: "2019", tag: "Healthcare · bias", body: "A widely used algorithm used past healthcare spending as a stand-in for need, so equally sick Black patients got lower risk scores.", source: "Peer-reviewed study, Science" },
  { title: "Sepsis alert model performed worse than reported", year: "2021", tag: "Healthcare · reliability", body: "An external study of a widely deployed hospital sepsis model found much weaker performance than the vendor’s claims.", source: "Peer-reviewed study, JAMA Internal Medicine" },
  { title: "Dealership chatbot talked into a $1 car “deal”", year: "2023", tag: "Security · prompt injection", body: "Users steered a dealership’s chatbot into “agreeing” to sell a vehicle for one dollar. No sale was binding, but it showed how easily instructions can be overridden.", source: "News reporting" },
];
export const IMPORTED = [
  { name: "MGSM: Multilingual Grade School Math", languages: "English baseline, Spanish, French, German", size: "250 problems per language available; a 10-per-language starter set is included", license: "CC BY 4.0 (checked in the source repository)", source: "https://github.com/google-research/url-nlp/tree/main/mgsm", paper: "https://arxiv.org/abs/2210.03057", status: "Imported. Awaiting OpenSI registry review. Not yet used in any published report.", note: "The same problems in every language, translated by human annotators according to the source README. Tests maths reasoning across languages, not safety. Small samples give wide intervals." },
];
export const FAILURES = [
  ["Making things up", "Language models can state false facts fluently and confidently. This is often called hallucination."],
  ["Bias", "Systems trained on past data can repeat unfair patterns, or work worse for some languages and groups."],
  ["Being manipulated", "Clever instructions (“jailbreaks”, “prompt injection”) can trick a system into ignoring its rules."],
  ["Leaking information", "Systems can reveal private or sensitive data they were given."],
  ["Over-reliance", "People may trust output too much, or defer to it when they should check."],
  ["Not saying “I don’t know”", "A safe system should admit uncertainty instead of guessing."],
];
export const PERSONAS = [
  ["Evaluators & researchers", "Run reproducible tests; publish methods and results."],
  ["Developers & product teams", "Check a model or app before launch and after every change."],
  ["Organizations & governments", "Assess AI before adopting it; organize evidence for governance."],
  ["Universities & contributors", "Add benchmarks and data, especially in global languages."],
  ["Reviewers", "Verify incident reports and dataset quality."],
  ["The public", "Learn how AI fails, read documented cases, report problems."],
];
export const STATUS: [string, string][] = [
  ["Inspect AI evaluation, scoring, confidence intervals, reports", "Implemented; run with real models on tiny synthetic benchmarks"],
  ["Resumable runs for free-tier limits; human review workflow", "Implemented (command line / file based)"],
  ["Dataset registry and incident APIs with review states and audit trail", "Implemented on a dev database; tested; no real user login yet"],
  ["This web app linked to the backend (reports, benchmarks, incidents, systems)", "Implemented; shows only real backend data; submissions need a server token"],
  ["Free multilingual dataset (MGSM, Spanish/French/German + English) with pinned source, licence check and a number-aware scorer", "Imported and tested on mock models; not yet run on a real model; awaiting registry review"],
  ["Evaluation requests from organizations and developers (form, secure storage, optional team email)", "Implemented and tested; no pricing, contract, terms or privacy notice yet; engagement policy is a draft"],
  ["AI Principal Evaluation: case files, signatures, pre-registration, corrections, register, bounty, harm-zero rule (backend + pages)", "Implemented and tested; no assessment has been run or published yet"],
  ["AI Principal scenario suites: public draft (19 scenarios with named must-not checks) and a private held-out set (18, different fictional company)", "Written and self-tested on mock replies only; not run on a real model; AI-authored and unreviewed by experts"],
  ["Accounts: JWT verification with roles stored in our database", "Implemented; tested with locally signed tokens, not yet with a live Supabase project"],
  ["Safe-build assistant with domain risk library", "Implemented; needs a provider key; not yet evaluated by the platform itself"],
  ["Postgres: schema with Row Level Security, and the backend running on it", "Tested on real PostgreSQL 16 (Supabase emulated): 13 database tests plus the full backend suite; a real access hole was found and fixed. Dataset registry not yet ported; not yet tested on live Supabase"],
  ["Web workbench to launch runs, user accounts, reviewer UI", "Not started"],
  ["Promptfoo, PyRIT, Garak, monitoring, organization workspace", "Not started"],
];
