export type Document = Record<string, unknown>;
export type QueryPage = {
  query_id: string;
  columns?: unknown[];
  rows: unknown[][];
  page?: {offset: number, next_offset: number | null, limit: number};
};
export class Workspace {
  constructor(baseUrl: string, apiKey: string);
  bind(): Promise<{session_id: string}>;
  execute(sql: string, params?: unknown[] | Document, limit?: number): Promise<QueryPage>;
  page(id: string, offset: number, limit?: number): Promise<QueryPage>;
  cancel(id: string): Promise<{cancelled: boolean}>;
  validate(plan: Document): Promise<Document>;
  explain(plan: Document): Promise<Document>;
  run(plan: Document): Promise<Document & {manifest_id: string}>;
  manifest(id: string): Promise<Document>;
}
