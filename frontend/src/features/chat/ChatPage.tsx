import { useQuery } from "@tanstack/react-query";
import {request} from "@/lib/api";
import type {ConversationDetail} from "./types";
import {MessageView} from "./MessageView";

export function ChatPage({id}:{id?:string}){
 const detail=useQuery({queryKey:["conversation",id],enabled:!!id,queryFn:({signal})=>request<ConversationDetail>("/conversations/"+encodeURIComponent(id!),{signal})});
 return <section className="chat-page">
  <h1 className="chat-title">{detail.data?.title??"Sohbet"}</h1>
  {detail.isLoading&&<p role="status">Sohbet yükleniyor…</p>}
  {detail.error&&<p role="alert">{detail.error.message}</p>}
  {detail.data?.messages.map(message=><MessageView key={message.id} message={message}/>)}
 </section>;
}
