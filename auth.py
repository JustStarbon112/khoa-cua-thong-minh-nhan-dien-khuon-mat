"""Module phụ cung cấp giao diện đăng ký/đăng nhập Firebase.

Không chạy file này trực tiếp. Chạy app.py; app.py sẽ import và đăng ký auth_bp.
Đăng nhập/đăng ký được phục vụ tại http://localhost:5000/login.
"""
import os
from flask import Blueprint, Response, render_template

TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app desgin")
auth_bp = Blueprint("auth", __name__, template_folder=TEMPLATES_DIR)

AUTH_PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Đăng nhập - Smart Door</title>
<style>
  *{box-sizing:border-box}
  body{font-family:system-ui,sans-serif;max-width:440px;margin:7vh auto;padding:0 16px;background:#f4f5f7;color:#20242b}
  .card{background:#fff;border-radius:16px;padding:24px;box-shadow:0 5px 24px #0001}
  h1{font-size:23px;margin:0 0 6px}h2{font-size:18px;margin:0 0 16px}
  .sub{color:#64748b;font-size:13px;line-height:1.5;margin:0 0 22px}
  .tabs{display:flex;gap:8px;margin-bottom:18px}
  .tabs button{flex:1;background:#e8edf5;color:#334155}
  .tabs button.active{background:#2563eb;color:#fff}
  label{display:block;font-size:13px;font-weight:650;color:#444;margin:10px 0 5px}
  input{width:100%;padding:12px;border:1px solid #cbd0d8;border-radius:8px;font-size:15px}
  button{width:100%;padding:13px;font-size:15px;border:0;border-radius:9px;color:#fff;cursor:pointer;font-weight:650;margin-top:12px}
  button:disabled{opacity:.55;cursor:not-allowed}
  .primary{background:#2563eb}.secondary{background:#64748b}
  .hidden{display:none!important}
  #authMsg{font-size:13px;line-height:1.5;margin:14px 0 0;white-space:pre-line;color:#64748b}
  .foot{font-size:12px;color:#64748b;margin-top:18px;line-height:1.5}
</style></head><body>
<div class="card">
  <h1>Hệ thống cửa thông minh</h1>
  <p class="sub">Đăng nhập tài khoản để truy cập Dashboard giám sát ESP32-S3.</p>
  <div class="tabs">
    <button type="button" id="showLogin" class="active">Đăng nhập</button>
    <button type="button" id="showRegister">Đăng ký</button>
  </div>
  <form id="loginForm">
    <h2>Đăng nhập Dashboard</h2>
    <label for="loginEmail">Email</label>
    <input id="loginEmail" type="email" autocomplete="username" placeholder="name@example.com" required>
    <label for="loginPassword">Mật khẩu tài khoản</label>
    <input id="loginPassword" type="password" autocomplete="current-password" minlength="6" placeholder="Nhập mật khẩu" required>
    <button class="primary" type="submit" id="loginBtn">ĐĂNG NHẬP</button>
    <button class="secondary" type="button" id="resetBtn">QUÊN MẬT KHẨU</button>
  </form>
  <form id="registerForm" class="hidden">
    <h2>Tạo tài khoản mới</h2>
    <label for="registerName">Họ và tên</label>
    <input id="registerName" type="text" maxlength="80" autocomplete="name" placeholder="Nguyễn Văn A" required>
    <label for="registerEmail">Email</label>
    <input id="registerEmail" type="email" autocomplete="email" placeholder="name@example.com" required>
    <label for="registerPassword">Mật khẩu (ít nhất 6 ký tự)</label>
    <input id="registerPassword" type="password" minlength="6" autocomplete="new-password" placeholder="Tạo mật khẩu" required>
    <label for="registerConfirm">Nhập lại mật khẩu</label>
    <input id="registerConfirm" type="password" minlength="6" autocomplete="new-password" placeholder="Nhập lại mật khẩu" required>
    <button class="primary" type="submit" id="registerBtn">TẠO TÀI KHOẢN</button>
  </form>
  <p id="authMsg" role="status" aria-live="polite">Đăng nhập hoặc đăng ký để tiếp tục.</p>
  <p class="foot">Tài khoản Dashboard được quản lý bởi Firebase Authentication. Mật khẩu mở cửa là chức năng riêng trên Dashboard.</p>
</div>
<script type="module">
import { initializeApp } from "https://www.gstatic.com/firebasejs/12.19.0/firebase-app.js";
import {
  getAuth, createUserWithEmailAndPassword, signInWithEmailAndPassword,
  onAuthStateChanged, updateProfile, sendPasswordResetEmail, signOut
} from "https://www.gstatic.com/firebasejs/12.19.0/firebase-auth.js";
import { firebaseConfig } from "/static/firebase_config.js";

const $ = (id) => document.getElementById(id);
let auth = null;
function message(text, error=false) {
  $("authMsg").textContent = text;
  $("authMsg").style.color = error ? "#c62828" : "#23833b";
}
function errorText(error) {
  const map = {
    "auth/email-already-in-use":"Email này đã được đăng ký.",
    "auth/invalid-email":"Địa chỉ email không hợp lệ.",
    "auth/weak-password":"Mật khẩu quá yếu. Hãy dùng ít nhất 6 ký tự.",
    "auth/invalid-credential":"Email hoặc mật khẩu không chính xác.",
    "auth/user-not-found":"Không tìm thấy tài khoản.",
    "auth/wrong-password":"Mật khẩu không chính xác.",
    "auth/too-many-requests":"Bạn thao tác quá nhiều lần. Vui lòng thử lại sau.",
    "auth/network-request-failed":"Không có kết nối Internet hoặc không truy cập được Firebase.",
    "auth/operation-not-allowed":"Chưa bật phương thức Email/Password trong Firebase Authentication."
  };
  return map[error?.code] || error?.message || "Có lỗi khi xác thực tài khoản.";
}
function loginMode() {
  $("loginForm").classList.remove("hidden");
  $("registerForm").classList.add("hidden");
  $("showLogin").classList.add("active");
  $("showRegister").classList.remove("active");
  message("Nhập email và mật khẩu tài khoản của bạn.");
}
function registerMode() {
  $("registerForm").classList.remove("hidden");
  $("loginForm").classList.add("hidden");
  $("showRegister").classList.add("active");
  $("showLogin").classList.remove("active");
  message("Tạo tài khoản mới bằng email hợp lệ và mật khẩu ít nhất 6 ký tự.");
}
$("showLogin").addEventListener("click", loginMode);
$("showRegister").addEventListener("click", registerMode);

try {
  if (!firebaseConfig.apiKey || firebaseConfig.apiKey.includes("PASTE_") ||
      !firebaseConfig.appId || firebaseConfig.appId.includes("PASTE_")) {
    throw new Error("Hãy điền apiKey và appId trong static/firebase_config.js trước.");
  }
  auth = getAuth(initializeApp(firebaseConfig));
} catch (error) {
  message(error.message || errorText(error), true);
  $("loginBtn").disabled = true;
  $("registerBtn").disabled = true;
  $("resetBtn").disabled = true;
}

async function syncProfile(user) {
  const idToken = await user.getIdToken(true);
  const response = await fetch("/api/auth/profile", {
    method:"POST",
    headers:{"Authorization":"Bearer " + idToken,"Content-Type":"application/json"},
    body:JSON.stringify({display_name:user.displayName || ""})
  });
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(result.message || "Server chưa xác minh được tài khoản.");
  }
}

if (auth) {
  onAuthStateChanged(auth, async (user) => {
    if (!user) return;
    message("Đang đăng nhập: " + user.email + ". Nhập thông tin để đổi tài khoản hoặc mở Dashboard.");
  });
}

$("registerForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!auth) return;
  const name = $("registerName").value.trim();
  const email = $("registerEmail").value.trim();
  const password = $("registerPassword").value;
  const confirm = $("registerConfirm").value;
  if (password.length < 6) return message("Mật khẩu phải có ít nhất 6 ký tự.", true);
  if (password !== confirm) return message("Hai mật khẩu không trùng khớp.", true);
  $("registerBtn").disabled = true;
  message("Đang tạo tài khoản...");
  try {
    const credential = await createUserWithEmailAndPassword(auth, email, password);
    await updateProfile(credential.user, {displayName:name});
    await syncProfile(credential.user);
    message("Đăng ký thành công. Đang chuyển đến Dashboard...");
    window.location.replace("/");
  } catch (error) {
    message(errorText(error), true);
    $("registerBtn").disabled = false;
  }
});

$("loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!auth) return;
  $("loginBtn").disabled = true;
  message("Đang đăng nhập...");
  try {
    const credential = await signInWithEmailAndPassword(
      auth, $("loginEmail").value.trim(), $("loginPassword").value
    );
    await syncProfile(credential.user);
    message("Đăng nhập thành công. Đang chuyển đến Dashboard...");
    window.location.replace("/");
  } catch (error) {
    message(errorText(error), true);
  } finally {
    $("loginBtn").disabled = false;
  }
});

$("resetBtn").addEventListener("click", async () => {
  if (!auth) return;
  const email = $("loginEmail").value.trim();
  if (!email) return message("Nhập email trước, sau đó nhấn Quên mật khẩu.", true);
  try {
    await sendPasswordResetEmail(auth, email);
    message("Đã gửi email đặt lại mật khẩu. Hãy kiểm tra hộp thư.");
  } catch (error) {
    message(errorText(error), true);
  }
});
</script></body></html>"""


@auth_bp.get("/login")
def login_page():
    return render_template("smart-lock-login.html")


@auth_bp.get("/signup")
@auth_bp.get("/register")
def signup_page():
    return render_template("smart-lock-signup.html")


@auth_bp.get("/login-legacy")
def login_legacy_page():
    return Response(AUTH_PAGE, mimetype="text/html")
