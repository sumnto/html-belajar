const authForm = document.querySelector("#authForm");
const authStatus = document.querySelector("#authStatus");
const usernameField = document.querySelector("#usernameField");
const passwordField = authForm.elements.password;
const authSubmit = document.querySelector("#authSubmit");
const authPanel = document.querySelector("#authPanel");
const learningApp = document.querySelector("#learningApp");
const lessonGrid = document.querySelector("#lessonGrid");
const quizForm = document.querySelector("#quizForm");
const quizQuestions = document.querySelector("#quizQuestions");
const quizResult = document.querySelector("#quizResult");
const lessonDialog = document.querySelector("#lessonDialog");
const completed = new Set();
const staticDemo = location.hostname.endsWith(".github.io") || location.protocol === "file:";
const demoLessons = [
  { slug:"structure", title:"Struktur Dokumen HTML", summary:"Kenali kerangka dasar yang dimiliki setiap halaman web.", duration:"8 menit", content:"Dokumen HTML dimulai dengan deklarasi doctype. Elemen html membungkus seluruh halaman, head berisi metadata, dan body berisi konten yang ditampilkan di browser.", code:'<!doctype html>\n<html lang="id">\n  <head>\n    <meta charset="utf-8">\n    <title>Halaman Saya</title>\n  </head>\n  <body>\n    <h1>Halo, dunia!</h1>\n  </body>\n</html>' },
  { slug:"text", title:"Judul, Paragraf & Semantik Teks", summary:"Susun isi dengan heading, paragraf, dan penekanan yang tepat.", duration:"10 menit", content:"Gunakan heading h1 sampai h6 secara berurutan untuk membentuk struktur dokumen. p digunakan untuk paragraf, strong untuk penekanan penting, dan em untuk penekanan ucapan.", code:"<h1>Belajar HTML</h1>\n<h2>Struktur teks</h2>\n<p>HTML menyusun konten untuk <strong>web</strong>.</p>\n<p>Ini adalah <em>penekanan</em>.</p>" },
  { slug:"links-media", title:"Tautan & Gambar", summary:"Hubungkan halaman dan tambahkan gambar yang aksesibel.", duration:"9 menit", content:"Elemen a membuat tautan dan atribut href menentukan tujuannya. Gambar memakai img dengan src dan teks alternatif alt yang menjelaskan informasi visualnya.", code:'<a href="https://example.com">Kunjungi situs</a>\n\n<img src="kucing.jpg" alt="Kucing tidur di kursi">' },
  { slug:"lists-tables", title:"Daftar & Tabel", summary:"Pilih daftar atau tabel sesuai bentuk informasi.", duration:"10 menit", content:"Gunakan ul untuk daftar tanpa urutan, ol untuk langkah berurutan, dan li untuk setiap item. Tabel cocok untuk data tabular: gunakan caption, thead, tbody, th, dan td.", code:"<ol>\n  <li>Buka editor</li>\n  <li>Tulis HTML</li>\n</ol>\n\n<table>\n  <caption>Nilai latihan</caption>\n  <tr><th>Nama</th><th>Nilai</th></tr>\n  <tr><td>Ani</td><td>95</td></tr>\n</table>" },
  { slug:"forms", title:"Formulir & Input", summary:"Kumpulkan informasi menggunakan form yang mudah digunakan.", duration:"12 menit", content:"Form mengelompokkan kontrol input. Hubungkan label dengan id input agar mudah diakses, pilih tipe input yang tepat, dan gunakan button untuk mengirim formulir.", code:'<form action="/daftar" method="post">\n  <label for="nama">Nama</label>\n  <input id="nama" name="nama" required>\n  <button type="submit">Daftar</button>\n</form>' },
  { slug:"semantic-accessibility", title:"HTML Semantik & Aksesibilitas", summary:"Buat struktur halaman yang jelas untuk semua pengguna.", duration:"12 menit", content:"Elemen semantik seperti header, nav, main, article, dan footer menjelaskan peran konten. Gunakan alt untuk gambar informatif, label untuk input, serta urutan heading yang masuk akal.", code:'<header><h1>Jurnal Web</h1></header>\n<nav aria-label="Utama">...</nav>\n<main>\n  <article>\n    <h2>HTML semantik</h2>\n    <p>Konten artikel.</p>\n  </article>\n</main>\n<footer>Hak cipta</footer>' },
];
const demoQuiz = [
  { id:"0", prompt:"Deklarasi apa yang menandai dokumen sebagai HTML modern?", options:[{id:"doctype",label:"<!doctype html>"},{id:"head",label:"<head>"},{id:"charset",label:"<meta charset>"}] },
  { id:"1", prompt:"Elemen mana yang menjadi judul utama konten halaman?", options:[{id:"h1",label:"<h1>"},{id:"title",label:"<title>"},{id:"p",label:"<p>"}] },
  { id:"2", prompt:"Atribut apa yang menentukan alamat tujuan tautan?", options:[{id:"src",label:"src"},{id:"href",label:"href"},{id:"alt",label:"alt"}] },
  { id:"3", prompt:"Elemen apa yang digunakan untuk menghubungkan teks label dengan input?", options:[{id:"for",label:"for"},{id:"value",label:"value"},{id:"target",label:"target"}] },
  { id:"4", prompt:"Elemen semantik mana yang membungkus konten utama halaman?", options:[{id:"main",label:"<main>"},{id:"span",label:"<span>"},{id:"small",label:"<small>"}] },
];
const demoAnswers = ["doctype", "h1", "href", "for", "main"];
let authMode = "login";
let lessons = [];
let activeLesson = null;
let quiz = [];

async function api(path, options = {}) {
  if (staticDemo) return demoApi(path, options);
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Permintaan tidak berhasil.");
  return result;
}

function demoApi(path, options) {
  const method = options.method || "GET";
  if (path === "/api/me") return Promise.resolve({ authenticated:true, user:{ id:0, username:"Tamu", email:"" } });
  if (path === "/api/lessons") {
    const saved = new Set(JSON.parse(localStorage.getItem("htmlBelajarProgress") || "[]"));
    return Promise.resolve({ lessons:demoLessons.map((lesson) => ({ ...lesson, completed:saved.has(lesson.slug) })) });
  }
  if (path === "/api/quiz") return Promise.resolve({ questions:demoQuiz });
  if (path === "/api/progress") {
    return Promise.resolve({
      completed:JSON.parse(localStorage.getItem("htmlBelajarProgress") || "[]"),
      totalLessons:demoLessons.length,
      latestQuiz:JSON.parse(localStorage.getItem("htmlLessonQuiz") || "null"),
    });
  }
  if (path.startsWith("/api/progress/") && method === "POST") {
    const saved = new Set(JSON.parse(localStorage.getItem("htmlBelajarProgress") || "[]"));
    const slug = decodeURIComponent(path.slice("/api/progress/".length));
    if (!demoLessons.some((lesson) => lesson.slug === slug)) return Promise.reject(new Error("Materi tidak ditemukan."));
    saved.add(slug);
    localStorage.setItem("htmlBelajarProgress", JSON.stringify([...saved]));
    return Promise.resolve({ completed:true, lesson:slug });
  }
  if (path === "/api/quiz/submit" && method === "POST") {
    const answers = JSON.parse(options.body || "{}").answers;
    if (!Array.isArray(answers) || answers.length !== demoAnswers.length) {
      return Promise.reject(new Error("Jawab semua pertanyaan sebelum mengirim kuis."));
    }
    const feedback = answers.map((answer, index) => answer === demoAnswers[index]);
    const result = { score:feedback.filter(Boolean).length, total:demoAnswers.length, feedback };
    result.passed = result.score >= 4;
    localStorage.setItem("htmlLessonQuiz", JSON.stringify({ score:result.score, total:result.total }));
    return Promise.resolve(result);
  }
  if (path === "/api/logout" && method === "POST") return Promise.resolve({ authenticated:false });
  return Promise.reject(new Error("Endpoint tidak ditemukan."));
}

function setStatus(element, message, kind = "") {
  element.textContent = message;
  element.classList.toggle("error", kind === "error");
  element.classList.toggle("success", kind === "success");
}

function setAuthMode(mode) {
  authMode = mode;
  const registering = mode === "register";
  usernameField.hidden = !registering;
  usernameField.querySelector("input").required = registering;
  passwordField.autocomplete = registering ? "new-password" : "current-password";
  authSubmit.textContent = registering ? "Buat Akun" : "Masuk";
  document.querySelectorAll(".auth-tab").forEach((tab) => {
    const active = tab.dataset.mode === mode;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-pressed", String(active));
  });
  setStatus(authStatus, "");
}

function setSignedIn(user) {
  authPanel.hidden = true;
  learningApp.hidden = false;
  document.querySelector(".member-nav").hidden = false;
  document.querySelector("#accountArea").hidden = false;
  document.querySelector("#welcomeText").textContent = `Halo, ${user.username}`;
}

function updateProgress(latestQuiz = null) {
  const count = completed.size;
  document.querySelector("#progressText").textContent = `${count} dari ${lessons.length} selesai`;
  document.querySelector("#progressBar").style.width = `${lessons.length ? count / lessons.length * 100 : 0}%`;
  document.querySelector("#progressTrack").setAttribute("aria-valuenow", String(count));
  document.querySelector("#latestQuiz").textContent = latestQuiz
    ? `Nilai kuis terakhir: ${latestQuiz.score}/${latestQuiz.total}`
    : "Kuis belum dikerjakan";
}

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function renderLessons() {
  lessonGrid.replaceChildren();
  lessons.forEach((lesson, index) => {
    const card = makeElement("article", `lesson-card${lesson.completed ? " completed" : ""}`);
    card.dataset.lesson = lesson.slug;
    const icon = makeElement("div", `lesson-icon ${["purple", "orange", "blue", "green", "purple", "blue"][index]}`, String(index + 1).padStart(2, "0"));
    icon.setAttribute("aria-hidden", "true");
    const content = makeElement("div", "lesson-content");
    content.append(
      makeElement("span", "lesson-number", `Pelajaran ${String(index + 1).padStart(2, "0")} · ${lesson.duration}`),
      makeElement("h3", "", lesson.title),
      makeElement("p", "", lesson.summary),
    );
    const button = makeElement("button", "lesson-button", lesson.completed ? "Selesai ✓" : "Pelajari →");
    button.type = "button";
    button.addEventListener("click", () => openLesson(lesson));
    card.append(icon, content, button);
    lessonGrid.append(card);
  });
}

function openLesson(lesson) {
  activeLesson = lesson;
  document.querySelector("#dialogTitle").textContent = lesson.title;
  document.querySelector("#dialogDuration").textContent = lesson.duration;
  document.querySelector("#dialogText").textContent = lesson.content;
  document.querySelector("#dialogCode").textContent = lesson.code;
  const completeButton = document.querySelector("#completeButton");
  completeButton.disabled = lesson.completed;
  completeButton.textContent = lesson.completed ? "Materi Selesai ✓" : "Tandai Selesai";
  lessonDialog.showModal();
}

function renderQuiz() {
  quizQuestions.replaceChildren();
  quiz.forEach((question, index) => {
    const fieldset = document.createElement("fieldset");
    const legend = makeElement("legend", "", `${index + 1}. ${question.prompt}`);
    fieldset.append(legend);
    question.options.forEach((option) => {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.type = "radio";
      input.name = `question-${question.id}`;
      input.value = option.id;
      input.required = true;
      label.append(input, document.createTextNode(` ${option.label}`));
      fieldset.append(label);
    });
    quizQuestions.append(fieldset);
  });
}

async function loadLearningApp() {
  const [lessonData, quizData, progressData] = await Promise.all([
    api("/api/lessons"),
    api("/api/quiz"),
    api("/api/progress"),
  ]);
  lessons = lessonData.lessons;
  quiz = quizData.questions;
  completed.clear();
  progressData.completed.forEach((slug) => completed.add(slug));
  lessons.forEach((lesson) => { lesson.completed = completed.has(lesson.slug); });
  renderLessons();
  renderQuiz();
  updateProgress(progressData.latestQuiz);
}

document.querySelectorAll(".auth-tab").forEach((tab) => {
  tab.addEventListener("click", () => setAuthMode(tab.dataset.mode));
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  authSubmit.disabled = true;
  setStatus(authStatus, authMode === "register" ? "Membuat akun..." : "Memeriksa akun...");
  const formData = new FormData(authForm);
  const payload = {
    email: formData.get("email"),
    password: formData.get("password"),
  };
  if (authMode === "register") payload.username = formData.get("username");
  try {
    const result = await api(`/api/${authMode}`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setSignedIn(result.user);
    await loadLearningApp();
  } catch (error) {
    setStatus(authStatus, error.message, "error");
  } finally {
    authSubmit.disabled = false;
  }
});

document.querySelector("#logoutButton").addEventListener("click", async () => {
  const logoutButton = document.querySelector("#logoutButton");
  logoutButton.disabled = true;
  try {
    await api("/api/logout", { method: "POST", body: "{}" });
    window.location.reload();
  } catch (error) {
    logoutButton.disabled = false;
    setStatus(authStatus, error.message, "error");
  }
});

document.querySelector(".dialog-close").addEventListener("click", () => lessonDialog.close());
lessonDialog.addEventListener("click", (event) => {
  if (event.target === lessonDialog) lessonDialog.close();
});

document.querySelector("#completeButton").addEventListener("click", async (event) => {
  if (!activeLesson || activeLesson.completed) return;
  const button = event.currentTarget;
  button.disabled = true;
  try {
    await api(`/api/progress/${encodeURIComponent(activeLesson.slug)}`, {
      method: "POST",
      body: "{}",
    });
    activeLesson.completed = true;
    completed.add(activeLesson.slug);
    renderLessons();
    updateProgress();
    button.textContent = "Materi Selesai ✓";
    lessonDialog.close();
  } catch (error) {
    button.disabled = false;
    button.textContent = error.message;
  }
});

quizForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submitButton = quizForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  setStatus(quizResult, "Memeriksa jawaban...");
  const formData = new FormData(quizForm);
  const answers = quiz.map((question) => formData.get(`question-${question.id}`));
  try {
    const result = await api("/api/quiz/submit", {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
    const message = result.passed
      ? `Hebat! Nilaimu ${result.score}/${result.total}. Kamu lulus kuis!`
      : `Nilaimu ${result.score}/${result.total}. Pelajari materinya lagi lalu coba kembali.`;
    setStatus(quizResult, message, result.passed ? "success" : "error");
    updateProgress({ score: result.score, total: result.total });
  } catch (error) {
    setStatus(quizResult, error.message, "error");
  } finally {
    submitButton.disabled = false;
  }
});

async function initialize() {
  try {
    if (staticDemo) {
      document.querySelector("#demoNotice").hidden = false;
      document.querySelector("#logoutButton").hidden = true;
      document.querySelector("#accountArea").classList.add("demo-account");
    }
    const result = await api("/api/me");
    if (!result.authenticated) return;
    setSignedIn(result.user);
    await loadLearningApp();
  } catch (error) {
    setStatus(authStatus, `Tidak dapat terhubung ke server: ${error.message}`, "error");
  }
}

const sections = [...document.querySelectorAll("main section[id]")];
const navLinks = [...document.querySelectorAll(".nav-link")];
const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    navLinks.forEach((link) => {
      link.classList.toggle("active", link.getAttribute("href") === `#${entry.target.id}`);
    });
  });
}, { rootMargin: "-40% 0px -55%" });
sections.filter((section) => section.id === "materi" || section.id === "kuis").forEach((section) => observer.observe(section));

initialize();
