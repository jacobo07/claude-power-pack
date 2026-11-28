# PRD (Tier 1 -- Standard Task) -- `mods/cpp-cognitive-runtime/hooks/policy.ts`

<!-- ADS:AUTO -->
_Auto-generated from source by ADS. This block is regenerated on change; edits here are overwritten._

**Files:** 1  ·  **LOC:** 259  ·  **Public symbols:** 29

### Public interface
- `export const RUNTIME_VERSION = '0.1.0'` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const COMPAT = ['2.1.296']` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const DEFAULT_MODES: Modes = { subagent: 'enforce', main: 'shadow', unit:` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const SKILL_CAPABLE_AGENTS = new Set(['general-purpose', 'claude', 'fork'` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const ALWAYS_KEEP = [/(^|[\\/])CLAUDE\.md$/i, /skill-rule-index\.md$/i, /` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const RULE_TRIGGERS: Record<string, RegExp> = {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function linkInstructionFiles(files: readonly InstructionFileInfo[], firs` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function firstHeading(content: string): string {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function subagentInstructions(kernel: string, files: readonly Instruction` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function decideSubagentAttachment(` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const WORK_CLASSES: Record<string, WorkClass> = {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const UNIT_DROPPED_ATTACHMENTS = new Set(['skill_listing', 'agent_listing` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const UNIT_DROPPED_SECTIONS = new Set(['memory'])` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function parseWorkUnit(text: string | null): WorkUnit | null {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function decideUnitTool(tool: string, unit: WorkUnit): 'keep' | 'defer' {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function decideUnitAttachment(` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function decideUnitSection(name: string): AttachmentDecision {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const ADVISORY_MARK = /advisory|never blocks|ignore otherwise|unverified;` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function advisoryBytes(text: string): number {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function repoKey(root: string | null): string {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function b64Prefix(b64: string, n: number): Uint8Array {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function fnv(s: string): string {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function imageDims(b64: string): { w: number; h: number } | null {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const PIXELS_PER_TOKEN = 750` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function imageTokens(w: number, h: number): number {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function rowFacts(blocks: readonly unknown[]): RowFacts {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export const ROTATE_CARRY_RATIO = 1` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function carryAdvice(floor: number, ctx: number, imageTok: number): Carry` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)
- `export function pageLines(listing: string, query: string, limit = 40): string {` (export, `mods/cpp-cognitive-runtime/hooks/policy.ts`)

### Dependencies
(none external)
<!-- /ADS:AUTO -->

<!-- ADS:OWNER -->
_Owner-authored. ADS never modifies this block._

- Brief: _(Owner-defined; fill in during planning.)_
- Acceptance criteria: _(Owner-defined; fill in during planning.)_
- Impact map: _(Owner-defined; fill in during planning.)_
- Test plan: _(Owner-defined; fill in during planning.)_
<!-- /ADS:OWNER -->
