export const meta = {
  name: 'feature-kickoff',
  description: 'From a feature spec.md, draft a config.md and a TC checklist',
  phases: [{ title: 'Draft' }],
};
phase('Draft');
const spec = args && args.spec ? args.spec : 'features/example/spec.md';
const out = await agent(
  `Read ${spec}. Draft (1) a filled config.md using the add-feature template and (2) a ` +
  `bulleted TC checklist covering iOS/Android/Web/moWeb/BE. Return both as markdown.`
);
return out;
