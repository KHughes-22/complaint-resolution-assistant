import type { ComplaintSummary } from "../types/complaint";
import "../styles/ComplaintCard.css";

import { useState } from "react";
import { useNavigate } from "react-router-dom";

type ComplaintCardProps = {
  complaint: ComplaintSummary;
  defaultExpanded?: boolean;
};

const ComplaintCard = ({complaint, defaultExpanded = false,}: ComplaintCardProps) => {
    const [isExpanded, setIsExpanded] = useState(defaultExpanded);
    const navigate = useNavigate();

    function handleClick(){
        navigate(`/conversationPage/${complaint.complaint_id}`)
    }

  return (
    <article className="complaint-card">
        <button
            type="button"
            className="complaint-card-summary"
            aria-expanded={isExpanded}
            onClick={() => setIsExpanded((previous) => !previous)}>

            <span>{complaint.complaint_id}</span>
            <span>Status: {complaint.status}</span>
            <span>Category: {complaint.category}</span>

            </button>

            {isExpanded && (
                <div className="complaint-card-details">
                    <p>{complaint.customer_narrative}</p>
                    <p>Customer: {complaint.customer_id}</p>
                    <button onClick={handleClick}>Start Investigation</button>
                </div>
            )}
    </article>
  );
};

export default ComplaintCard;