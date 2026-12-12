import { toast } from "@/components/ui/Controls";
import { ApiError } from "./api";

export function notifyError(error: Error) {
  if (error.name === "AbortError") return;
  if (error instanceof ApiError && error.code === "DOCUMENT_EXISTS") {
    toast.info(error.message);
  } else {
    toast.error(error.message);
  }
}
