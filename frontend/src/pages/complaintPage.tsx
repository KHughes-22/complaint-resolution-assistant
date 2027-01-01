import { useLoaderData } from "react-router-dom";
import type { getComplaints } from "../api/complaints";
import ComplaintCard from "../components/ComplaintCard";

const ComplaintsPage = () => {
  const complaints = useLoaderData<typeof getComplaints>();

  return (
    <div className="complaints-page">
      <h1>Complaints</h1>

      {complaints.map((complaint) => ( <ComplaintCard key={complaint.complaint_id} complaint={complaint}/>))}
      
    </div>
  );
};

export default ComplaintsPage;