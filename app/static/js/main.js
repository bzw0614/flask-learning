/* Flask 学习实验室 · 交互脚本（无框架依赖） */
(function () {
  "use strict";

  var root = document.documentElement;

  // ---------- 主题切换 ----------
  var themeToggle = document.querySelector("[data-theme-toggle]");
  function updateThemeButton() {
    if (!themeToggle) return;
    var isDark = root.getAttribute("data-theme") === "dark";
    themeToggle.setAttribute("aria-label", isDark ? "切换到亮色主题" : "切换到暗色主题");
    themeToggle.setAttribute("title", isDark ? "切换到亮色主题" : "切换到暗色主题");
  }
  if (themeToggle) {
    updateThemeButton();
    themeToggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem("theme", next);
      } catch (e) { /* 忽略隐私模式下的存储错误 */ }
      updateThemeButton();
    });
  }

  // ---------- 移动端导航 ----------
  var nav = document.querySelector(".nav");
  var navToggle = document.querySelector(".nav-toggle");
  if (nav && navToggle) {
    navToggle.addEventListener("click", function () {
      var isOpen = nav.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", String(isOpen));
      navToggle.setAttribute("aria-label", isOpen ? "关闭导航菜单" : "打开导航菜单");
    });

    document.addEventListener("click", function (event) {
      if (!nav.contains(event.target) && nav.classList.contains("is-open")) {
        nav.classList.remove("is-open");
        navToggle.setAttribute("aria-expanded", "false");
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        nav.classList.remove("is-open");
        navToggle.setAttribute("aria-expanded", "false");
        navToggle.focus();
      }
    });
  }

  // ---------- 闪存消息 ----------
  document.querySelectorAll("[data-flash]").forEach(function (flash) {
    var close = flash.querySelector("[data-flash-close]");
    if (close) {
      close.addEventListener("click", function () {
        flash.remove();
      });
    }
    window.setTimeout(function () {
      if (!flash.isConnected) return;
      flash.style.transition = "opacity .25s ease, transform .25s ease";
      flash.style.opacity = "0";
      flash.style.transform = "translateX(16px)";
      window.setTimeout(function () { flash.remove(); }, 260);
    }, 6000);
  });

  // ---------- 危险操作确认 ----------
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm") || "确定执行此操作吗？")) {
        event.preventDefault();
      }
    });
  });

  // ---------- 复制按钮 ----------
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var text = button.getAttribute("data-copy") || "";
      var original = button.getAttribute("data-copy-label") || button.textContent;
      function done() {
        button.textContent = "已复制";
        window.setTimeout(function () { button.textContent = original; }, 1800);
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(done).catch(function () {
          button.textContent = "复制失败";
        });
      } else {
        var textarea = document.createElement("textarea");
        textarea.value = text;
        textarea.setAttribute("readonly", "");
        textarea.style.position = "fixed";
        textarea.style.opacity = "0";
        document.body.appendChild(textarea);
        textarea.select();
        try {
          document.execCommand("copy");
          done();
        } catch (e) {
          button.textContent = "复制失败";
        }
        document.body.removeChild(textarea);
      }
    });
  });
})();
