import { createBrowserRouter } from "react-router-dom";
import ComplaintsPage from "./pages/complaintPage";
import ConversationPage from "./pages/conversationPage";
import { getComplaints } from "./api/complaints";
import type { Actor } from "./types/actor";

const actor: Actor = {
    id: "EMP009",
    role: "Analyst",
    type: "human",

};

export const router = createBrowserRouter([
  {
    path: "/",
    element: <ComplaintsPage />,
    loader: () => getComplaints(actor)
  },
  {
    path: "/conversationPage/:complaintId",
    element: <ConversationPage />,
  },
  {
    path: "*",
    element: <h1>Page not found</h1>,
  },
]);