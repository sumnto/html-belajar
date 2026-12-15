const lessons = {
  structure: { title:"Struktur Dasar HTML", text:"Setiap dokumen HTML memiliki kerangka utama. <html> membungkus seluruh halaman, <head> menyimpan informasi halaman, dan <body> berisi konten yang terlihat.", code:"<!doctype html>\n<html>\n  <head>\n    <title>Halaman Saya</title>\n  </head>\n  <body>\n    Konten halaman\n  </body>\n</html>" },
  text: { title:"Judul & Teks", text:"Gunakan <h1> sampai <h6> untuk judul berdasarkan tingkat kepentingannya. Gunakan <p> untuk paragraf dan <strong> untuk teks yang perlu ditekankan.", code:"<h1>Judul Utama</h1>\n<h2>Subjudul</h2>\n<p>Ini adalah sebuah <strong>paragraf</strong>.</p>" },
  media: { title:"Link & Gambar", text:"Tag <a> membuat tautan melalui atribut href. Tag <img> menampilkan gambar melalui atribut src dan sebaiknya selalu dilengkapi atribut alt.", code:'<a href="https://example.com">Kunjungi situs</a>\n\n<img src="foto.jpg" alt="Foto contoh">' },
  lists: { title:"Daftar & Tabel", text:"<ul> membuat daftar tak berurutan, <ol> membuat daftar bernomor, dan setiap butir ditulis dengan <li>. Tabel dibangun dengan <table>, <tr>, dan <td>.", code:"<ul>\n  <li>Belajar HTML</li>\n  <li>Belajar CSS</li>\n</ul>\n\n<table>\n  <tr><td>Kolom 1</td><td>Kolom 2</td></tr>\n</table>" }
};

const dialog = document.querySelector("#lessonDialog");
const dialogTitle = document.querySelector("#dialogTitle");
const dialogText = document.querySelector("#dialogText");
const dialogCode = document.querySelector("#dialogCode");
const completeButton = document.querySelector("#completeButton");
let activeCard = null;

const completed = new Set(JSON.parse(localStorage.getItem("htmlLessonProgress") || "[]"));

function updateProgress() {
  completed.forEach((lesson) => {
    const card = document.querySelector(`[data-lesson="${lesson}"]`);
    if (card) card.classList.add("completed");
  });
  document.querySelector("#progressText").textContent = `${completed.size} dari 4 selesai`;
  document.querySelector("#progressBar").style.width = `${completed.size * 25}%`;
}

document.querySelectorAll(".lesson-button").forEach((button) => {
  button.addEventListener("click", () => {
    activeCard = button.closest(".lesson-card");
    const lesson = lessons[button.dataset.topic];
    dialogTitle.textContent = lesson.title;
    dialogText.textContent = lesson.text;
    dialogCode.textContent = lesson.code;
    completeButton.textContent = completed.has(activeCard.dataset.lesson) ? "Sudah Selesai" : "Tandai Selesai";
    dialog.showModal();
  });
});

completeButton.addEventListener("click", () => {
  if (!activeCard) return;
  completed.add(activeCard.dataset.lesson);
  localStorage.setItem("htmlLessonProgress", JSON.stringify([...completed]));
  activeCard.classList.add("completed");
  completeButton.textContent = "Sudah Selesai";
  updateProgress();
});

document.querySelector(".dialog-close").addEventListener("click", () => dialog.close());
dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });

document.querySelector("#quiz").addEventListener("submit", (event) => {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  let score = 0;
  if (data.get("q1") === "h1") score++;
  if (data.get("q2") === "href") score++;
  const result = document.querySelector("#quizResult");
  result.textContent = score === 2
    ? "Sempurna! Kamu menjawab semua pertanyaan dengan benar."
    : `Kamu mendapat ${score} dari 2 jawaban benar. Coba pelajari materinya lagi!`;
});

const sections = [...document.querySelectorAll("main section[id]")];
const navLinks = [...document.querySelectorAll(".nav-link")];
const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    navLinks.forEach((link) => link.classList.toggle("active", link.getAttribute("href") === `#${entry.target.id}`));
  });
}, { rootMargin:"-40% 0px -55%" });
sections.forEach((section) => observer.observe(section));
updateProgress();
