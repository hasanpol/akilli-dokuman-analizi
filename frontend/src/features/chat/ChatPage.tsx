import { useQuery } from "@tanstack/react-query";
import {request} from "@/lib/api";
import type {ConversationDetail} from "./types";
import {MessageView} from "./MessageView";
import {useState,type RefObject} from "react";
import {useChatStream} from "./useChatStream";
import {useChatScroll} from "./useChatScroll";
import {notifyError} from "@/lib/notifyError";

export function ChatPage({id,scrollRef}:{id?:string;scrollRef:RefObject<HTMLElement|null>}){
 const stream=useChatStream(id);
 const [text,setText]=useState("");
 const detail=useQuery({queryKey:["conversation",id],enabled:!!id,queryFn:({signal})=>request<ConversationDetail>("/conversations/"+encodeURIComponent(id!),{signal})});
 const messages=[...(detail.data?.messages??[]),...stream.pending];
 const scroll=useChatScroll(scrollRef,messages.map(m=>m.content).join(""));
 return <section className="chat-page">
  <h1 className="chat-title">{detail.data?.title??"Sohbet"}</h1>
  {detail.isLoading&&<p role="status">Sohbet yükleniyor…</p>}
  {detail.error&&<p role="alert">{detail.error.message}</p>}
  {messages.map((message,index)=><MessageView key={message.id+":"+index} message={message}>
   {message.role==="assistant"&&<div className="message-actions">
    <button onClick={()=>void navigator.clipboard.writeText(message.content).catch(notifyError)}>Kopyala</button>
    {index===messages.length-1&&<button disabled={stream.busy} onClick={()=>{const question=messages.slice(0,index).findLast(m=>m.role==="user");if(question)void stream.send(question.content)}}>Yeniden üret</button>}
   </div>}
  </MessageView>)}
  <p role="status" aria-live="polite">{stream.status}</p>
  {stream.error&&<p role="alert">{stream.error}</p>}
  {scroll.away&&<button className="to-bottom" onClick={scroll.bottom}>↓ En sona git</button>}
  {id&&<form onSubmit={e=>{e.preventDefault();if(text.trim()){void stream.send(text.trim());setText("");scroll.bottom()}}}>
   <textarea aria-label="Sorunu yaz" value={text} onChange={e=>setText(e.target.value)} maxLength={4000}/>
   {stream.busy?<button type="button" onClick={stream.stop}>Durdur</button>:<button disabled={!text.trim()}>Gönder</button>}
  </form>}
 </section>;
}
