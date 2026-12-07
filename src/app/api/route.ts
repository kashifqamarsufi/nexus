import { authorize } from '@/lib/api-access'
import { NextResponse } from "next/server";

export async function GET(request: Request) {
  const denied = authorize(request)
  if (denied) return denied
  return NextResponse.json({ message: "Hello, world!" });
}