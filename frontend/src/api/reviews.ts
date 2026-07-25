import apiClient from "./client";

export interface Review {
  id: number;
  booking: number;
  rating: number;
  comment: string;
  created_at: string;
}

export async function getReviews(providerId: number | string): Promise<Review[]> {
  const res = await apiClient.get("/reviews/", { params: { provider: providerId } });
  return res.data;
}

export async function createReview(
  bookingId: number,
  rating: number,
  comment: string,
): Promise<Review> {
  const res = await apiClient.post("/reviews/", { booking: bookingId, rating, comment });
  return res.data;
}
