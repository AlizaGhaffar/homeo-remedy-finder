import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

/** Aliases of generated OpenAPI types (no hand-written duplicates). */
export type Rubric = components["schemas"]["RubricOut"];
export type RubricSearch = components["schemas"]["RubricSearchOut"];
export type SymptomPart = components["schemas"]["SymptomPartOut"];
export type RemedySummary = components["schemas"]["RemedyOut"];
export type RemedyResult = components["schemas"]["RemedyResultOut"];
export type RepertorizeResponse = components["schemas"]["RepertorizeResponse"];
export type RemedyDetail = components["schemas"]["RemedyDetailOut"];
export type Dataset = components["schemas"]["DatasetOut"];
export type SelectedRubricIn = components["schemas"]["SelectedRubricIn"];

/** Thrown for any non-OK response; message is safe to show to the doctor. */
export class ApiError extends Error {}

const client = createClient<paths>({ baseUrl: "" });

function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (!result.response.ok) {
    const detail = (result.error as { detail?: unknown } | undefined)?.detail;
    throw new ApiError(
      typeof detail === "string" ? detail : "Something went wrong. Please try again.",
    );
  }
  return result.data as T;
}

export async function searchRubrics(q: string, signal?: AbortSignal): Promise<RubricSearch> {
  return unwrap(await client.GET("/api/rubrics/search", { params: { query: { q } }, signal }));
}

export async function searchRemedies(q: string, signal?: AbortSignal): Promise<RemedySummary[]> {
  return unwrap(await client.GET("/api/remedies/search", { params: { query: { q } }, signal }));
}

export async function repertorize(rubrics: SelectedRubricIn[]): Promise<RepertorizeResponse> {
  return unwrap(await client.POST("/api/repertorize", { body: { rubrics } }));
}

export async function getRemedy(id: number): Promise<RemedyDetail> {
  return unwrap(await client.GET("/api/remedies/{remedy_id}", { params: { path: { remedy_id: id } } }));
}

export async function getDataset(): Promise<Dataset | null> {
  return unwrap(await client.GET("/api/dataset"));
}
