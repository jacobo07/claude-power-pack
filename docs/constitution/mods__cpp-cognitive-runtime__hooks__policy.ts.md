# Constitution -- `mods/cpp-cognitive-runtime/hooks/policy.ts`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

The following public surface is the module's behavioural contract. Removing or breaking any of it is a breaking change.

- `export const RUNTIME_VERSION = '0.1.0'`
- `export const COMPAT = ['2.1.296']`
- `export const DEFAULT_MODES: Modes = { subagent: 'enforce', main: 'shadow', unit:`
- `export const SKILL_CAPABLE_AGENTS = new Set(['general-purpose', 'claude', 'fork'`
- `export const ALWAYS_KEEP = [/(^|[\\/])CLAUDE\.md$/i, /skill-rule-index\.md$/i, /`
- `export const RULE_TRIGGERS: Record<string, RegExp> = {`
- `export function linkInstructionFiles(files: readonly InstructionFileInfo[], firs`
- `export function firstHeading(content: string): string {`
- `export function subagentInstructions(kernel: string, files: readonly Instruction`
- `export function decideSubagentAttachment(`
- `export const WORK_CLASSES: Record<string, WorkClass> = {`
- `export const UNIT_DROPPED_ATTACHMENTS = new Set(['skill_listing', 'agent_listing`
- `export const UNIT_DROPPED_SECTIONS = new Set(['memory'])`
- `export function parseWorkUnit(text: string | null): WorkUnit | null {`
- `export function decideUnitTool(tool: string, unit: WorkUnit): 'keep' | 'defer' {`
- `export function decideUnitAttachment(`
- `export function decideUnitSection(name: string): AttachmentDecision {`
- `export const ADVISORY_MARK = /advisory|never blocks|ignore otherwise|unverified;`
- `export function advisoryBytes(text: string): number {`
- `export function repoKey(root: string | null): string {`
- `export function b64Prefix(b64: string, n: number): Uint8Array {`
- `export function fnv(s: string): string {`
- `export function imageDims(b64: string): { w: number; h: number } | null {`
- `export const PIXELS_PER_TOKEN = 750`
- `export function imageTokens(w: number, h: number): number {`
- `export function rowFacts(blocks: readonly unknown[]): RowFacts {`
- `export const ROTATE_CARRY_RATIO = 1`
- `export function carryAdvice(floor: number, ctx: number, imageTok: number): Carry`
- `export function pageLines(listing: string, query: string, limit = 40): string {`
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Invariants that must never change: _(Owner-defined; fill in during planning.)_
- Hard rules specific to this module: _(Owner-defined; fill in during planning.)_
- What breaks downstream if violated: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
