export type Complaint = {
  complaint_id: string;
  customer_id: string;
  category: string;
  customer_narrative: string;
  status: string;
  history: {
    status_history_id: number;
    new_status: string;
    comments: string;
  }[];
  linked_service_requests: {
    request_id: string;
    request_type: string;
    status: string;
  }[];
};


export type ComplaintSummary = {
  complaint_id: string;
  customer_id: string;
  category: string;
  customer_narrative: string;
  status: string;
}