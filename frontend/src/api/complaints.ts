import type { ComplaintSummary } from "../types/complaint";
import type {Actor} from "../types/actor";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;


export async function getComplaints(actor:Actor): Promise<ComplaintSummary[]> {
  console.log("Fetching:", `${API_BASE_URL}/complaints`);
  const response = await fetch(`${API_BASE_URL}/complaints`, 
    {headers: {"X-Actor-Id": actor.id, "X-Actor-Role": actor.role, "X-Actor-Type": actor.type}})

  if (!response.ok) {
    throw new Error(`Could not load complaints (${response.status})`);
  }

  return response.json();
}
