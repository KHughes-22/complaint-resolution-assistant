import { useNavigate } from "react-router-dom";

const ConversationPage = () => {
    const navigate = useNavigate();

    function handleClick(){
        navigate('/');
    }
    return(
        <div>
            <p>conversationPage</p>
            <button onClick={handleClick}></button>
        </div>
    );
};

export default ConversationPage