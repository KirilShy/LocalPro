import apiClient from "./client";
import type { Review } from "./reviews";

export interface Booking {
  id: number;
  availability: number;
  status: string;
  created_at: string;
  provider_name: string;
  service_title: string;
  start_time: string;
  end_time: string;
  review: Review | null;
}

export async function createBooking(availabilityId: number): Promise<Booking> {
  const res = await apiClient.post("/bookings/create/", {
    availability_id: availabilityId,
  });
  return res.data;
}

export async function getMyBookings(): Promise<Booking[]> {
  const res = await apiClient.get("/bookings/mine/");
  return res.data;
}
