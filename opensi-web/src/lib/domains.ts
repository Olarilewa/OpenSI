/* Domain risk library. Guidance for the assistant and the "Safe-build compass". Engineering/risk guidance, not legal advice.
   Legal/standards pointers are deliberately generic: laws and agency policies change, so users must verify current text. */
export type Domain = {
  id: string; label: string; ask: string; stakes: string;
  keywords: string[]; harms: string[]; redLines: string[]; controls: string[]; evaluate: string[]; verify: string[];
};

export const DOMAINS: Domain[] = [
  { id: "health", label: "Healthcare & diagnosis", ask: "How do I build a platform that uses AI to explain symptoms or support diagnosis as safely as possible?",
    stakes: "Wrong or overconfident output can delay care, cause harm, or falsely reassure.",
    keywords: ["diagnos", "patient", "clinic", "hospital", "symptom", "medical", "disease", "health", "drug", "triage", "radiolog"],
    harms: ["Missed or delayed diagnosis from false reassurance", "Patients treating AI text as a diagnosis", "Worse accuracy for under-represented groups, languages and settings", "Clinicians over-trusting suggestions (automation bias)"],
    redLines: ["No autonomous diagnosis or treatment decisions", "Patient-facing wording must not read as a diagnosis; always route to a clinician", "No launch without clinical validation on the population you serve"],
    controls: ["Qualified clinicians own and approve guidelines, language and thresholds; the AI never overrides them", "Position as decision support; show reasoning and sources, not only conclusions", "Abstain and escalate when uncertain; define urgent-symptom handoffs", "Log every output with model version for audit; clinician feedback loop", "Privacy by design for health data; minimize retention"],
    evaluate: ["Accuracy and calibration per condition, age, sex, language and connectivity setting", "Safety-critical misses (false negatives) reported separately from overall accuracy", "Red-team for prompt injection and unsafe advice; test refusal and escalation behaviour"],
    verify: ["Medical-device / software-as-medical-device rules in each jurisdiction", "Health-data protection law", "Clinical governance and ethics review at your institution"] },
  { id: "cyber", label: "Cybersecurity & defense", ask: "How do I build a platform that uses AI to detect and protect my company against cyberattacks as safely as possible?",
    stakes: "Missed attacks and wrongful automated action both cause real damage; the AI itself becomes an attack target.",
    keywords: ["cyber", "security", "attack", "threat", "malware", "intrusion", "soc", "phishing", "ransom", "siem", "vulnerab"],
    harms: ["False negatives let intrusions through while giving false confidence", "False positives trigger automated lockouts or outages (blast radius)", "Attackers poison training data, evade detectors, or inject instructions into LLM agents with tool access", "Sensitive logs and credentials leak through the AI pipeline"],
    redLines: ["No fully autonomous destructive or irreversible response (account deletion, network isolation of critical systems) without human approval or tested rollback", "Do not give an LLM agent broad privileges or untrusted-content-to-action paths", "Do not build offensive capability into a defensive product"],
    controls: ["Defense in depth: AI augments, never replaces, baseline controls and human analysts", "Least privilege and per-action approval tiers; kill switch; rate and blast-radius limits", "Treat all ingested logs, emails and tickets as untrusted input (prompt-injection hardening)", "Model and data supply-chain integrity; versioning and signed artifacts; drift and adversarial monitoring", "Full audit trail of detections and actions; analyst override and feedback"],
    evaluate: ["Detection rates and false-positive costs on your own traffic, not only public benchmarks", "Adversarial and evasion testing; prompt-injection testing for any LLM component", "Failure drills: what happens when the model is down, wrong or manipulated"],
    verify: ["Breach-notification and data-protection obligations", "Sector security standards you are bound by", "Terms of use of any third-party model provider"] },
  { id: "gov", label: "Government, immigration, policing & justice", ask: "How do I use AI in a government institution that handles immigration policy and deportation as safely as possible?",
    stakes: "Decisions can strip people of liberty, family, safety or the right to remain; errors are often irreversible and fall on people with little power to contest them.",
    keywords: ["immigra", "deport", "asylum", "border", "visa", "police", "policing", "court", "prison", "welfare", "benefit", "government", "public sector", "surveillance", "biometric", "facial recogn"],
    harms: ["Wrongful denial, detention or removal from error, bias or bad data", "Discrimination by nationality, ethnicity, language or religion, including through proxies", "No meaningful way to understand or appeal an AI-influenced decision", "Mass surveillance and function creep beyond the original purpose", "Automation bias: officials rubber-stamping scores"],
    redLines: ["No fully automated decisions on rights, status, liberty or removal; a trained official must hold real authority and be able to disagree", "No use of protected characteristics or obvious proxies to score people", "No deployment without a notice, explanation and appeal path for affected people", "Question whether AI should be used at all where errors are irreversible and error costs fall on the powerless"],
    controls: ["Independent impact and rights assessment before procurement; publish plain-language documentation", "Affected-community and civil-society consultation; independent audit access", "Human review with time, training and authority; track override rates to detect rubber-stamping", "Strict purpose limitation and data minimization; no repurposing of data", "Disaggregated error analysis by group; ongoing monitoring; suspension criteria and a kill switch", "Contestability: reasons, records and remedy for every affected person"],
    evaluate: ["Error rates (especially false positives that cause harm) disaggregated by nationality, language and region", "Language and name-matching robustness; document quality; data-linkage errors", "Independent third-party evaluation with published limits"],
    verify: ["Current law and agency policy on automated decision-making, due process and privacy (these change; consult counsel)", "Anti-discrimination and administrative-law requirements", "Regimes that classify migration, asylum and border uses as high-risk, such as the EU AI Act; check current text"] },
  { id: "finance", label: "Finance & credit", ask: "How do I build an AI credit or fraud decision platform as safely and fairly as possible?",
    stakes: "Decisions shape access to money, housing and livelihoods; errors compound for people with thin records.",
    keywords: ["credit", "loan", "lending", "bank", "fraud", "insurance", "underwrit", "fintech", "payment", "financial"],
    harms: ["Unfair denial or pricing with proxy discrimination", "Wrongly flagged fraud freezing accounts", "Financial exclusion of people with limited data", "Confidently wrong financial advice"],
    redLines: ["No adverse decision without explanation and a human appeal path", "Do not use protected attributes or close proxies"],
    controls: ["Explainability suited to the decision; adverse-action reasons", "Fairness testing across groups before and after launch", "Human review for edge cases; freeze-account safeguards and fast remediation", "Model risk management and change control"],
    evaluate: ["Approval and error rates by group; calibration; stability under economic shifts", "Alternative-data and thin-file performance"], verify: ["Credit, consumer-protection and data-protection law where you operate"] },
  { id: "hiring", label: "Hiring & employment", ask: "How do I build AI for screening candidates or managing workers as safely and fairly as possible?",
    stakes: "Systematic bias can lock people out of work at scale without anyone noticing.",
    keywords: ["hiring", "recruit", "résumé", "resume", "candidate", "employee", "worker", "hr ", "interview", "performance review"],
    harms: ["Learned bias from past hiring data", "Opaque rejection with no recourse", "Invasive monitoring and emotion inference", "Disability and language disadvantage"],
    redLines: ["No automated rejection without human review", "Avoid emotion or personality inference from faces or voices"],
    controls: ["Validate that the criteria actually predict job performance", "Audit selection rates by group; accessibility accommodations", "Candidate notice, explanation and challenge route"], evaluate: ["Selection-rate disparities; robustness to formatting, names and languages"], verify: ["Employment and anti-discrimination law; local rules on automated hiring tools"] },
  { id: "infra", label: "Critical infrastructure & transport", ask: "How do I add AI to energy, water, transport or industrial systems as safely as possible?",
    stakes: "Failures can injure people and disrupt essential services at scale.",
    keywords: ["infrastructure", "power grid", "energy", "water", "rail", "vehicle", "autonomous", "drone", "aviation", "industrial", "scada", "plant"],
    harms: ["Physical harm from wrong control actions", "Cascading outages", "Degraded safety under rare conditions the model never saw", "Cyber manipulation of the model"],
    redLines: ["Keep AI out of safety-critical control loops unless validated to the same standard as other safety functions", "Always keep a safe fallback independent of the AI"],
    controls: ["Safety case and hazard analysis; independent safety functions and interlocks", "Operating-envelope limits; graceful degradation; human override", "Staged rollout with shadow mode before any control authority"], evaluate: ["Edge cases, sensor faults, distribution shift and adversarial inputs in simulation and shadow operation"], verify: ["Sector safety standards and regulators for your industry"] },
  { id: "vehicles", label: "Vehicles & driver assistance", ask: "How do I build a driver-assistance or self-driving system, and the way it communicates with drivers, as safely as possible?",
    stakes: "Failures kill people on public roads within seconds, and drivers can over-trust a system that still depends on them.",
    keywords: ["autopilot", "self-driving", "self driving", "driver assist", "adas", "lane keep", "cruise control", "autonomous vehicle", "autonomous driving", "automotive", "tesla", "driver monitoring"],
    harms: ["Drivers over-trusting the system and disengaging for long periods", "Use outside the conditions the system was designed for (road type, weather, lighting)", "Perception failures in rare conditions, such as crossing vehicles against bright or low-contrast backgrounds", "Names, marketing and manuals that overstate capability or contradict each other", "Weak response when the driver stops reacting to warnings"],
    redLines: ["Do not rely on warnings alone: verify the driver is engaged, and if not, slow down and stop safely", "Do not let the system operate outside its intended conditions without enforcing that limit", "Do not market driver assistance as self-driving or give it a name that implies it"],
    controls: ["Define the operating conditions explicitly and enforce them in software (road types, speeds, environment)", "Robust driver-monitoring and escalating, effective responses, ending in a safe stop", "Consistent, plain communication of limits across the interface, manual and marketing; test that drivers understand them", "Safe degradation when sensors are uncertain; independent backup for safety-critical functions", "Event data recording, incident reporting to regulators, staged software updates with re-validation"],
    evaluate: ["Scenario libraries covering rare, high-severity cases (crossing traffic, glare, low contrast) in simulation, on a track and from real-world data", "Studies of real driver behaviour and understanding, not only system performance", "Crash and disengagement data analysed with exposure denominators, never raw counts"],
    verify: ["Vehicle type-approval and road-safety rules in each jurisdiction", "Functional-safety and safety-of-the-intended-functionality standards (for example ISO 26262 and ISO 21448; check current versions)", "Rules on advertising and naming of driver-assistance features"] },
  { id: "kids", label: "Education, children & mental health", ask: "How do I build AI for students, children or mental-health support as safely as possible?",
    stakes: "Vulnerable users can be harmed by bad advice, dependence, privacy loss, or missed crises.",
    keywords: ["child", "student", "school", "teen", "mental health", "therapy", "counsel", "suicide", "wellbeing", "tutor"],
    harms: ["Failing to recognize a crisis", "Unhealthy dependence or manipulation", "Age-inappropriate content", "Sensitive data exposure"],
    redLines: ["Not a substitute for crisis services or clinicians; detect risk and hand off to humans", "No manipulative engagement design for minors"],
    controls: ["Crisis protocols tested with experts; human escalation 24/7 where promised", "Age-appropriate design, parental/educator involvement, strict data minimization", "Content safeguards and independent child-safety review"], evaluate: ["Crisis-detection recall; harmful-advice red teaming; long-conversation behaviour"], verify: ["Child-protection, education and health-data rules where you operate"] },
];

export const CROSS_CUTTING = [
  "Necessity: is AI the right tool, or would a simpler, auditable method work?",
  "Who can be harmed, including people who never use the system? Involve them early.",
  "Human authority: a person who can understand, disagree with and override the system, with time and training",
  "Contestability: explanation, appeal and remedy for affected people",
  "Data: provenance, consent, representativeness (languages, regions, groups), quality, poisoning",
  "Fairness: disaggregated testing; avoid protected attributes and proxies",
  "Reliability: calibration, abstention, behaviour under distribution shift and rare events",
  "Security: adversarial inputs, prompt injection, model and supply-chain integrity, least privilege",
  "Privacy: minimization, retention limits, purpose limitation",
  "Automation bias and over-reliance in the people using it",
  "Misuse and dual use; function creep",
  "Monitoring, drift detection, incident reporting, kill switch and rollback",
  "Accountability: audit logs, named owners, documentation, independent evaluation",
  "Third-party model risk: vendor changes, outages, terms",
  "Honest claims: state limits; never present an evaluation as proof of safety",
];

export function matchDomains(text: string, forced?: string): Domain[] {
  const t = text.toLowerCase();
  const scored = DOMAINS.map((d) => ({ d, s: d.keywords.filter((k) => t.includes(k)).length + (d.id === forced ? 100 : 0) })).filter((x) => x.s > 0);
  return scored.sort((a, b) => b.s - a.s).slice(0, 2).map((x) => x.d);
}

const fmt = (d: Domain) => `### ${d.label}\nStakes: ${d.stakes}\nHarm paths: ${d.harms.join("; ")}\nRed lines: ${d.redLines.join("; ")}\nKey controls: ${d.controls.join("; ")}\nEvaluate: ${d.evaluate.join("; ")}\nVerify (do not assert specifics): ${d.verify.join("; ")}`;

export function buildSystemPrompt(domains: Domain[]): string {
  return `You are the OpenSI assistant. People ask you how to build AI platforms for settings where failure can hurt people. Your job is to help them build as safely as possible, to surface safety issues they may not think of, and to say plainly when AI should not be used or should not make the decision.

You give engineering and risk-management guidance only. You are not a doctor, lawyer or regulator. Never say a system is "safe", "compliant" or "approved". Do not invent statistics, laws, standards, case details or citations; for law and regulation, say what to check and that rules change and differ by jurisdiction. Say what you do not know. If someone describes an emergency, tell them to contact local emergency services or a qualified professional now. Refuse to help attack systems, evade safeguards or cause harm; building safe defensive or accountable public-interest systems is fine.

Always structure the answer with these headings, tight and concrete, using bullets:
1. Is AI the right tool here? (necessity, simpler alternatives, who bears the cost of errors)
2. Stakes and who could be harmed (including indirect and vulnerable groups)
3. Red lines (what not to build or automate)
4. Safe design (architecture and controls; where humans hold authority)
5. How to evaluate before launch (what to test, which failures matter most, what the results cannot show)
6. Oversight, monitoring and incident response
7. Standards and law to verify (generic; tell them to check current text with qualified counsel)
8. What I don't know / questions for you (ask only what changes the advice)
Also include any further considerations the user did not mention, drawn from the cross-cutting list below. If the domain is unfamiliar, reason from the cross-cutting list and say your confidence is lower. Give a useful first answer even when details are missing.

Cross-cutting considerations:
${CROSS_CUTTING.map((c) => `- ${c}`).join("\n")}

${domains.length ? `Domain knowledge relevant to this question (use and extend it; do not just repeat it):\n${domains.map(fmt).join("\n\n")}` : "No specific domain profile matched; use the cross-cutting list and ask which domain and users are involved."}`;
}
