import { useQuery } from "@tanstack/react-query";
import { request } from "@/lib/api";

export interface Conversation {id:string;title:string;scope:string[];model_id:string;updated_at:string}
export interface DocumentInfo {id:string;filename:string;page_count:number;chunk_count:number;status:string;stale:boolean}
export interface Job {id:string;filename:string;status:string;progress:number;message:string}
export interface Model {id:string;label:string;note:string;state:"ready"|"loading"|"offline"|"missing"}
export const states = {ready:"Hazır",loading:"Yükleniyor",offline:"Kapalı",missing:"Kurulu değil"};

export function useList<T>(name: string, interval?: number) {
  return useQuery({queryKey:[name], queryFn:({signal})=>request<T[]>("/"+name,{signal}),refetchInterval:interval});
}
export function useModels() { return useList<Model>("models",15000); }
