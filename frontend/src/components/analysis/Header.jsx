import { MessageCircle, Sparkles } from "lucide-react";

export default function Header(){

    return(

        <div className="analysis-header">

            <div>

                <h1>Repository Analysis</h1>

                <p>
                    AI powered insights into your codebase
                </p>

            </div>

            <button className="chat-btn">

                <MessageCircle size={20}/>

                AI Chat

            </button>

        </div>

    );

}