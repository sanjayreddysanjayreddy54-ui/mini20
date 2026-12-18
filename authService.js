import apiClient from "./api";

/**
 * Service handling user authentication requests (Registration, Login, and Session validation).
 */

export async function registerUser({ name, email, password }) {
  const response = await apiClient.post("/api/auth/register", {
    name,
    email,
    password,
  });
  return response.data;
}

export async function loginUser({ email, password }) {
  const response = await apiClient.post("/api/auth/login", {
    email,
    password,
  });
  return response.data;
}

export async function getCurrentUser() {
  const response = await apiClient.get("/api/auth/me");
  return response.data;
}

export async function getForgotPasswordStatus() {
  const response = await apiClient.get("/api/auth/forgot-password/status");
  return response.data;
}

export async function requestForgotPasswordOtp({ email }) {
  const response = await apiClient.post(
    "/api/auth/forgot-password/request-otp",
    { email },
    { timeout: 25000 }
  );
  return response.data;
}

export async function verifyForgotPasswordOtp({ email, otp }) {
  const response = await apiClient.post("/api/auth/forgot-password/verify-otp", {
    email,
    otp,
  });
  return response.data;
}

export async function resetPassword({ email, otp, new_password }) {
  const response = await apiClient.post("/api/auth/forgot-password/reset", {
    email,
    otp,
    new_password,
  });
  return response.data;
}

export async function resetPasswordDirect({ email, new_password }) {
  const response = await apiClient.post("/api/auth/forgot-password", {
    email,
    new_password,
  });
  return response.data;
}
