(() => {
  const { ApiClient, I18N, ExamComponents } = window;
  const {
    COMPETITIVE_EXAMS,
    COMPETITIVE_STATES,
    SCHOOL_BOARDS,
    SCHOOL_CLASSES,
    SCHOOL_STREAMS,
    SUBJECT_LIST,
    isSeniorClass,
    getSubjectsForCriteria,
    escapeHtml,
    pickQuestionContent,
    renderPracticeCard,
    evaluateAnswer,
    isQuestionAnswered,
    toServerAnswerPayload,
    defaultDraft,
    renderQuestionForm,
    buildPayloadFromDraft,
    compressImageFile
  } = ExamComponents;

  const state = {
    medium: localStorage.getItem("examsetu_medium") || "en",
    bilingual: localStorage.getItem("examsetu_bilingual") === "true",
    authTab: "login", // 'login' | 'register' | 'reset'
    otpHint: null,    // { mobile, purpose, demoOtp }
    tab: "mock",      // Second screen right after login = Mock Test
    user: null,
    stats: null,
    catalog: [],
    verifiedQuestions: [],
    myQuestions: [],
    adminQueue: [],
    adminUsers: [],
    adminSection: "questions", // 'questions' | 'users'
    adminSubTab: "pending",
    mockHistory: [],
    mockSummary: null,
    connError: null,
    filters: {
      examName: "all",
      qtype: "all",
      subject: "all",
      mediumFilter: "all"
    },
    practiceIdx: 0,
    practiceState: {},
    mockConfig: {
      exam_category: "competitive",
      exam_name: "all",
      state_name: "all",
      grade: "all",
      stream: "all",
      medium: localStorage.getItem("examsetu_medium") || "en",
      subject: "all",
      topic: "all",
      num_questions: 10
    },
    mockSession: null,
    submitDraft: defaultDraft()
  };

  const els = {
    main: document.getElementById("app-main"),
    nav: document.getElementById("bottom-nav"),
    desktopNav: document.getElementById("desktop-nav"),
    appTitle: document.getElementById("app-title"),
    appSubtitle: document.getElementById("app-subtitle"),
    btnMedEn: document.getElementById("btn-med-en"),
    btnMedHi: document.getElementById("btn-med-hi"),
    btnMedGu: document.getElementById("btn-med-gu"),
    btnBilingual: document.getElementById("btn-bilingual"),
    btnAccount: document.getElementById("btn-account"),
    userAvatar: document.getElementById("user-avatar"),
    userChipLabel: document.getElementById("user-chip-label"),
    connBanner: document.getElementById("conn-banner"),
    modalBackdrop: document.getElementById("modal-backdrop"),
    modalSheet: document.getElementById("modal-sheet"),
    toast: document.getElementById("toast")
  };

  let toastTimer = null;
  let mockTimerHandle = null;

  function showToast(msg) {
    els.toast.textContent = msg;
    els.toast.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => els.toast.classList.add("hidden"), 3400);
  }

  function t() {
    return I18N[state.medium] || I18N.en;
  }

  function blankInteractionState() {
    return {
      selectedOption: null,
      selectedBool: null,
      oneWordText: "",
      showHint: false,
      activeLeft: null,
      matchPairs: {},
      checked: false,
      isCorrect: false
    };
  }

  function resetPracticeInteraction() {
    state.practiceState = blankInteractionState();
  }

  function stopMockTimer() {
    if (mockTimerHandle) {
      clearInterval(mockTimerHandle);
      mockTimerHandle = null;
    }
  }

  function formatSeconds(sec) {
    const safe = Math.max(0, Number(sec) || 0);
    const m = Math.floor(safe / 60);
    const s = safe % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  }

  function startMockTimer() {
    stopMockTimer();
    mockTimerHandle = setInterval(() => {
      const ms = state.mockSession;
      if (!ms || ms.result) {
        stopMockTimer();
        return;
      }
      ms.elapsedSec += 1;
      const curQ = ms.questions[ms.currentIdx];
      if (curQ && !ms.locked[curQ.id]) {
        ms.questionTimeLeft[curQ.id] = Math.max(0, (ms.questionTimeLeft[curQ.id] ?? 60) - 1);
        const qRem = ms.questionTimeLeft[curQ.id];
        const qPill = document.getElementById("mock-q-timer-pill");
        const qBar = document.getElementById("mock-q-progress");
        const examPill = document.getElementById("mock-exam-timer-pill");
        if (qPill) {
          qPill.textContent = `${formatSeconds(qRem)} / 01:00`;
          qPill.classList.toggle("warn", qRem <= 20 && qRem > 10);
          qPill.classList.toggle("danger", qRem <= 10);
        }
        if (qBar) {
          qBar.style.width = `${Math.round((qRem / 60) * 100)}%`;
          qBar.classList.toggle("warn", qRem <= 20 && qRem > 10);
          qBar.classList.toggle("danger", qRem <= 10);
        }
        if (examPill) {
          const totalLeft = Math.max(0, ms.questions.length * 60 - ms.elapsedSec);
          examPill.textContent = `${formatSeconds(ms.elapsedSec)} (${formatSeconds(totalLeft)})`;
        }

        if (qRem <= 0) {
          ms.locked[curQ.id] = true;
          const nextUnlocked = findNextUnlockedIndex(ms, ms.currentIdx);
          if (nextUnlocked !== -1) {
            ms.currentIdx = nextUnlocked;
            showToast(`Q${ms.questions.indexOf(curQ) + 1} 1-min time up — moved to Q${nextUnlocked + 1}.`);
            renderMock();
          } else {
            showToast("Exam time completed — submitting automatically!");
            finalizeMockSubmission();
          }
        }
      }
    }, 1000);
  }

  function findNextUnlockedIndex(ms, fromIdx) {
    const n = ms.questions.length;
    for (let step = 1; step <= n; step++) {
      const idx = (fromIdx + step) % n;
      const q = ms.questions[idx];
      if (!ms.locked[q.id]) return idx;
    }
    return -1;
  }

  async function refreshSessionAndData() {
    if (ApiClient.getToken()) {
      try {
        const res = await ApiClient.me();
        state.user = res.user;
      } catch (err) {
        if (err.status === 401 || err.status === 403) {
          ApiClient.setToken("");
          state.user = null;
        }
      }
    } else {
      state.user = null;
    }
    await loadAllTabData();
  }

  async function loadAllTabData() {
    try {
      const [statsRes, catRes, qRes] = await Promise.all([
        ApiClient.stats(),
        ApiClient.catalog(),
        ApiClient.listQuestions({
          scope: "verified",
          exam_name: state.filters.examName,
          qtype: state.filters.qtype,
          subject: state.filters.subject,
          medium: state.filters.mediumFilter === "mine"
            ? state.medium
            : (state.filters.mediumFilter === "all" ? "" : state.filters.mediumFilter)
        })
      ]);
      state.connError = null;
      state.stats = statsRes;
      state.catalog = catRes.items || [];
      state.verifiedQuestions = qRes.questions || [];
      if (state.practiceIdx >= state.verifiedQuestions.length) {
        state.practiceIdx = 0;
        resetPracticeInteraction();
      }

      if (state.user) {
        const [mineRes, histRes] = await Promise.all([
          ApiClient.listQuestions({ scope: "mine" }),
          ApiClient.mockHistory()
        ]);
        state.myQuestions = mineRes.questions || [];
        state.mockHistory = histRes.history || [];
        state.mockSummary = histRes.summary || null;
        if (state.user.role === "admin") {
          const [adminQRes, adminURes] = await Promise.all([
            ApiClient.listQuestions({ scope: "admin_queue", status: state.adminSubTab }),
            ApiClient.adminListUsers()
          ]);
          state.adminQueue = adminQRes.questions || [];
          state.adminUsers = adminURes.users || [];
        } else {
          state.adminQueue = [];
          state.adminUsers = [];
        }
      } else {
        state.myQuestions = [];
        state.mockHistory = [];
        state.mockSummary = null;
        state.adminQueue = [];
        state.adminUsers = [];
      }
    } catch (err) {
      state.connError = err.message || "Cannot reach server.";
      showToast(state.connError);
    }
    render();
  }

  function setMedium(newMed) {
    state.medium = newMed;
    state.mockConfig.medium = newMed;
    localStorage.setItem("examsetu_medium", newMed);
    if (state.user) {
      ApiClient.updateMe({ preferred_medium: newMed }).catch(() => {});
    }
    render();
  }

  function toggleBilingual() {
    state.bilingual = !state.bilingual;
    localStorage.setItem("examsetu_bilingual", String(state.bilingual));
    render();
  }

  function renderHeader() {
    const tr = t();
    els.appTitle.textContent = tr.appTitle;
    els.appSubtitle.textContent = tr.appSubtitle;
    els.btnMedEn.classList.toggle("active", state.medium === "en");
    els.btnMedHi.classList.toggle("active", state.medium === "hi");
    els.btnMedGu.classList.toggle("active", state.medium === "gu");
    els.btnBilingual.classList.toggle("active", state.bilingual);
    els.btnBilingual.title = tr.bilingualHint;

    if (state.user) {
      const initials = (state.user.display_name || state.user.username || "?").charAt(0).toUpperCase();
      els.userAvatar.textContent = initials;
      els.userAvatar.classList.toggle("admin", state.user.role === "admin");
      els.userChipLabel.textContent = state.user.display_name.split(" ")[0];
      els.btnAccount.classList.remove("hidden");
    } else {
      els.userAvatar.textContent = "?";
      els.userAvatar.classList.remove("admin");
      els.userChipLabel.textContent = tr.signIn;
      els.btnAccount.classList.add("hidden");
    }

    if (state.connError) {
      const retryLbl = state.medium === "hi" ? "पुनः प्रयास" : (state.medium === "gu" ? "ફરી પ્રયાસ" : "Retry");
      const srvLbl = state.medium === "hi" ? "सर्वर" : (state.medium === "gu" ? "સર્વર" : "Server");
      els.connBanner.classList.remove("hidden");
      els.connBanner.innerHTML = `
        <span>⚠️ ${escapeHtml(state.connError)}</span>
        <div style="display:flex;gap:6px;flex-shrink:0">
          ${ApiClient.isBundledAppOrigin() ? `<button type="button" class="btn btn-outline btn-sm" id="btn-conn-config">${escapeHtml(srvLbl)}</button>` : ""}
          <button type="button" class="btn btn-primary btn-sm" id="btn-conn-retry">${escapeHtml(retryLbl)}</button>
        </div>`;
    } else {
      els.connBanner.classList.add("hidden");
      els.connBanner.innerHTML = "";
    }
  }

  function renderNavBars() {
    if (!state.user) {
      els.nav.classList.add("hidden");
      els.nav.innerHTML = "";
      els.desktopNav.classList.add("hidden");
      els.desktopNav.innerHTML = "";
      return;
    }
    els.nav.classList.remove("hidden");
    els.desktopNav.classList.remove("hidden");
    const tr = t();
    const pendingCnt = state.user?.role === "admin" ? (state.stats?.admin_pending_count || 0) : 0;

    const items = [
      {
        id: "mock",
        label: tr.navMock,
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 1.5M9 2h6"/></svg>`
      },
      {
        id: "practice",
        label: tr.navPractice,
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>`
      },
      {
        id: "submit",
        label: tr.navSubmit,
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>`
      },
      {
        id: "mine",
        label: tr.navMine,
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M16 13H8M16 17H8M10 9H8"/></svg>`
      }
    ];

    if (state.user?.role === "admin") {
      items.push({
        id: "admin",
        label: tr.navAdmin,
        pending: pendingCnt,
        icon: `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>`
      });
    }

    els.nav.innerHTML = items
      .map(
        (it) => `
        <button type="button" class="nav-item ${state.tab === it.id ? "active" : ""}" data-tab="${it.id}">
          ${it.pending > 0 ? `<span class="nav-badge">${it.pending}</span>` : ""}
          ${it.icon}
          <span>${escapeHtml(it.label)}</span>
        </button>`
      )
      .join("");

    els.desktopNav.innerHTML = items
      .map(
        (it) => `
        <button type="button" class="desktop-nav-btn ${state.tab === it.id ? "active" : ""}" data-tab="${it.id}">
          <span>${escapeHtml(it.label)}</span>
          ${it.pending > 0 ? `<span class="desktop-badge">${it.pending}</span>` : ""}
        </button>`
      )
      .join("");
  }

  function renderServerConfigBlock() {
    if (!ApiClient.isBundledAppOrigin()) return "";
    const currentUrl = ApiClient.getServerUrl();
    const lbl = state.medium === "hi" ? "बैकएंड सर्वर URL" : (state.medium === "gu" ? "બેકએન્ડ સર્વર URL" : "Backend Server URL");
    const help = "Enter production HTTPS URL or local PC IP (e.g. http://192.168.1.5:8080)";
    const btnLbl = "Save & Connect";
    return `
      <div class="divider"></div>
      <div class="form-group" style="margin-bottom:8px">
        <label class="form-label">${escapeHtml(lbl)}</label>
        <div style="display:flex;gap:6px">
          <input type="url" class="input" id="input-server-url" value="${escapeHtml(currentUrl)}" placeholder="https://svlexamsetu.example.com" />
          <button type="button" class="btn btn-soft btn-sm" id="btn-save-server">${escapeHtml(btnLbl)}</button>
        </div>
        <span style="font-size:0.72rem;color:var(--text-soft)">${escapeHtml(help)}</span>
      </div>`;
  }

  // ---- FIRST SCREEN: Welcome + Login + OTP Registration + OTP Password Reset ----
  function renderWelcome() {
    const tr = t();
    const totalVerified = state.stats?.total_verified ?? 0;

    let otpBanner = "";
    if (state.otpHint && state.otpHint.demoOtp) {
      otpBanner = `
        <div class="info-banner" style="margin-bottom:10px">
          <strong>Demo OTP (${escapeHtml(state.otpHint.mobile)}):</strong>
          <span style="font-size:1rem;font-weight:900;letter-spacing:2px">${escapeHtml(state.otpHint.demoOtp)}</span>
          <div style="font-size:0.74rem;margin-top:2px">Demo OTP shown when external SMS gateway is not configured.</div>
        </div>`;
    }

    let formHtml = "";
    if (state.authTab === "login") {
      formHtml = `
        <form id="welcome-login-form">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.userOrMobileLabel)}</label>
            <input type="text" class="input" name="username" required autocomplete="username" placeholder="student1 or 9000000002" />
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.passwordLabel)}</label>
            <input type="password" class="input" name="password" required autocomplete="current-password" />
          </div>
          <button type="submit" class="btn btn-primary btn-block">${escapeHtml(tr.signIn)}</button>
        </form>
        <div style="text-align:center;margin-top:10px">
          <button type="button" class="btn btn-outline btn-sm" data-auth-tab="reset">${escapeHtml(tr.forgotPasswordLink)}</button>
        </div>
        <div class="divider"></div>
        <div class="form-label" style="margin-bottom:6px">${escapeHtml(tr.demoAccountsTitle)}</div>
        <div class="btn-row">
          <button type="button" class="btn btn-soft btn-sm" data-demo-login="student1:student123">Student 1 (EN)</button>
          <button type="button" class="btn btn-soft btn-sm" data-demo-login="student2:student123">Student 2 (हिंदी)</button>
          <button type="button" class="btn btn-outline btn-sm" data-demo-login="admin:admin123">Admin</button>
        </div>`;
    } else if (state.authTab === "register") {
      const mobVal = state.otpHint?.purpose === "register" ? state.otpHint.mobile : "";
      formHtml = `
        ${otpBanner}
        <form id="welcome-register-form">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.mobileLabel)}</label>
            <div style="display:flex;gap:6px">
              <input type="tel" class="input" id="reg-mobile" name="mobile_number" value="${escapeHtml(mobVal)}" placeholder="9876543210" required />
              <button type="button" class="btn btn-soft btn-sm" style="white-space:nowrap" id="btn-send-reg-otp">${escapeHtml(tr.sendOtpBtn)}</button>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.otpCodeLabel)}</label>
            <input type="text" class="input" name="otp_code" maxlength="6" placeholder="123456" required />
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.usernameLabel)}</label>
              <input type="text" class="input" name="username" required placeholder="rahul_01" />
            </div>
            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.displayNameLabel)}</label>
              <input type="text" class="input" name="display_name" required placeholder="Rahul Verma" />
            </div>
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.preferredMediumLabel)}</label>
              <select class="select" name="preferred_medium">
                <option value="en" ${state.medium === "en" ? "selected" : ""}>English</option>
                <option value="hi" ${state.medium === "hi" ? "selected" : ""}>हिंदी (Hindi)</option>
                <option value="gu" ${state.medium === "gu" ? "selected" : ""}>ગુજરાતી (Gujarati)</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.passwordLabel)}</label>
              <input type="password" class="input" name="password" minlength="6" required />
            </div>
          </div>
          <button type="submit" class="btn btn-emerald btn-block">${escapeHtml(tr.verifyRegisterBtn)}</button>
        </form>`;
    } else if (state.authTab === "reset") {
      const mobVal = state.otpHint?.purpose === "reset_password" ? state.otpHint.mobile : "";
      formHtml = `
        ${otpBanner}
        <form id="welcome-reset-form">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.mobileLabel)}</label>
            <div style="display:flex;gap:6px">
              <input type="tel" class="input" id="reset-mobile" name="mobile_number" value="${escapeHtml(mobVal)}" placeholder="9000000002" required />
              <button type="button" class="btn btn-soft btn-sm" style="white-space:nowrap" id="btn-send-reset-otp">${escapeHtml(tr.sendOtpBtn)}</button>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.otpCodeLabel)}</label>
            <input type="text" class="input" name="otp_code" maxlength="6" placeholder="123456" required />
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.newPasswordLabel)}</label>
            <input type="password" class="input" name="new_password" minlength="6" required />
          </div>
          <button type="submit" class="btn btn-primary btn-block">${escapeHtml(tr.resetPasswordBtn)}</button>
        </form>`;
    }

    els.main.innerHTML = `
      <div class="welcome-wrap">
        <section class="hero-card">
          <div style="display:flex;align-items:center;gap:12px;margin-bottom:8px">
            <img src="assets/icon.svg" alt="ExamSetu" style="width:46px;height:46px;border-radius:12px;background:#fff" />
            <div>
              <h2 style="margin:0">${escapeHtml(tr.welcomeTitle)}</h2>
              <div style="font-size:0.78rem;opacity:0.9">${totalVerified} ${escapeHtml(tr.statVerified)} • EN / हिंदी / ગુજરાતી</div>
            </div>
          </div>
          <p style="margin-bottom:0">${escapeHtml(tr.welcomeDesc)}</p>
        </section>

        <section class="card">
          <div class="seg-tabs" style="margin-bottom:14px">
            <button type="button" class="seg-tab ${state.authTab === "login" ? "active" : ""}" data-auth-tab="login">${escapeHtml(tr.signIn)}</button>
            <button type="button" class="seg-tab ${state.authTab === "register" ? "active" : ""}" data-auth-tab="register">${escapeHtml(tr.signUp)}</button>
            <button type="button" class="seg-tab ${state.authTab === "reset" ? "active" : ""}" data-auth-tab="reset">${escapeHtml(tr.resetPwTab)}</button>
          </div>
          ${formHtml}
          ${renderServerConfigBlock()}
          <div style="margin-top:12px;text-align:center">
            <a href="privacy-policy.html" target="_blank" style="font-size:0.78rem;color:var(--primary)">${escapeHtml(tr.privacyLink)}</a>
          </div>
        </section>
      </div>
    `;
  }

  // ---- SECOND SCREEN: Competitive vs School Mock Test Config, Runner, Scorecard & Review ----
  function catalogMatchesMedium(item, med) {
    if (med === "en") return Boolean(item.has_en);
    if (med === "hi") return Boolean(item.has_hi);
    if (med === "gu") return Boolean(item.has_gu);
    return true;
  }

  function getFilteredCatalog(upToLevel) {
    const mc = state.mockConfig;
    const isSchool = mc.exam_category === "school_exam";
    return state.catalog.filter((item) => {
      if (item.exam_category !== mc.exam_category) return false;
      if (upToLevel === "category") return true;

      if (mc.exam_name !== "all" && item.exam_name !== mc.exam_name) return false;
      if (upToLevel === "exam") return true;

      if (!isSchool) {
        if (mc.state_name !== "all" && item.state_name !== mc.state_name) return false;
      } else {
        if (mc.grade !== "all" && item.grade !== mc.grade) return false;
        if (isSeniorClass(mc.grade) && mc.stream !== "all" && item.stream !== mc.stream && item.stream !== "All") return false;
      }
      if (upToLevel === "scope") return true;

      if (!catalogMatchesMedium(item, mc.medium)) return false;
      if (upToLevel === "medium") return true;

      if (mc.subject !== "all" && item.subject !== mc.subject) return false;
      if (upToLevel === "subject") return true;

      if (mc.topic !== "all" && item.topic !== mc.topic) return false;
      return true;
    });
  }

  function renderMock() {
    const tr = t();
    if (state.mockSession?.result) {
      renderMockResult(tr);
      return;
    }
    if (state.mockSession) {
      renderMockActive(tr);
      return;
    }

    const totalVerified = state.stats?.total_verified ?? 0;
    const testsTaken = state.mockSummary?.total_exams ?? (state.stats?.user_stats?.mock_tests_completed ?? 0);
    const overallPct = state.mockSummary ? `${state.mockSummary.overall_percentage}%` : `${state.stats?.user_stats?.mock_overall_percentage ?? 0}%`;

    const mc = state.mockConfig;
    const isSchool = mc.exam_category === "school_exam";

    // Build exam/board choices combining standard options + any extra from catalog
    const catExamNames = [...new Set(getFilteredCatalog("category").map((x) => x.exam_name))];
    const baseExams = isSchool ? SCHOOL_BOARDS : COMPETITIVE_EXAMS;
    const examList = [...new Set([...baseExams, ...catExamNames])];

    // States (Competitive) or Classes + Stream (School)
    const stateList = [...new Set([...COMPETITIVE_STATES, ...getFilteredCatalog("exam").map((x) => x.state_name).filter((s) => s && s !== "All")])];
    const classList = SCHOOL_CLASSES;
    const showStream = isSchool && isSeniorClass(mc.grade);
    if (!showStream) mc.stream = "all";

    // Subjects tailored to criteria + any existing in catalog
    const ruleSubjects = getSubjectsForCriteria(mc.exam_category, mc.exam_name, mc.grade, mc.stream);
    const catalogSubjects = [...new Set(getFilteredCatalog("medium").map((x) => x.subject))];
    const subjectList = [...new Set([...ruleSubjects, ...catalogSubjects])];
    if (mc.subject !== "all" && !subjectList.includes(mc.subject)) mc.subject = "all";

    const topicList = [...new Set(getFilteredCatalog("subject").map((x) => x.topic))];
    if (mc.topic !== "all" && !topicList.includes(mc.topic)) mc.topic = "all";

    const matchingCount = getFilteredCatalog("all").reduce((accCnt, row) => accCnt + Number(row.cnt || 0), 0);
    const effectiveQCount = matchingCount > 0 ? Math.min(mc.num_questions, matchingCount) : 0;

    const presets = [
      { exam_category: "competitive", exam_name: "Bank PRO", state_name: "all", grade: "all", stream: "all", subject: "all", label: "Bank PRO" },
      { exam_category: "competitive", exam_name: "Patwari", state_name: "all", grade: "all", stream: "all", subject: "all", label: "Patwari" },
      { exam_category: "competitive", exam_name: "JEE", state_name: "all", grade: "all", stream: "all", subject: "all", label: "JEE" },
      { exam_category: "competitive", exam_name: "NEET", state_name: "all", grade: "all", stream: "all", subject: "all", label: "NEET" },
      { exam_category: "school_exam", exam_name: "CBSE", state_name: "all", grade: "Class 10", stream: "all", subject: "science", label: "CBSE 10th Sci" },
      { exam_category: "school_exam", exam_name: "GBSE", state_name: "all", grade: "Class 10", stream: "all", subject: "all", label: "GBSE 10th" }
    ];
    state._homePresets = presets;

    const sum = state.mockSummary || {
      total_exams: testsTaken,
      total_score: state.stats?.user_stats?.mock_total_score ?? 0,
      total_marks: state.stats?.user_stats?.mock_total_marks ?? 0,
      overall_percentage: state.stats?.user_stats?.mock_overall_percentage ?? 0,
      average_percentage: 0
    };

    const historyHtml = state.mockHistory.length
      ? state.mockHistory.map((h) => {
          const scopeLabel = h.exam_name === "all" ? tr.allExamsOpt : h.exam_name;
          const subParts = [
            h.exam_category === "competitive" ? "Competitive (+1/-1)" : "School (+1/0)",
            h.state_name && h.state_name !== "all" && h.state_name !== "All" ? h.state_name : null,
            h.grade && h.grade !== "all" && h.grade !== "All" ? h.grade : null,
            h.stream && h.stream !== "all" && h.stream !== "All" ? h.stream : null,
            h.subject === "all" ? tr.subjects.all : (tr.subjects[h.subject] || h.subject),
            h.medium.toUpperCase()
          ].filter(Boolean);
          const pct = h.percentage ?? (h.total_marks > 0 ? Math.round((h.score / h.total_marks) * 1000) / 10 : 0);
          return `
            <div class="card" style="padding:12px;margin-bottom:8px">
              <div class="section-header" style="margin-bottom:5px">
                <strong>${escapeHtml(scopeLabel)}</strong>
                <div style="display:flex;align-items:center;gap:6px">
                  <span class="badge ${pct >= 50 ? "badge-verified" : "badge-pending"}">${h.score} / ${h.total_marks} (${pct}%)</span>
                  <button type="button" class="btn btn-soft btn-sm" data-review-past="${h.id}">${escapeHtml(tr.reviewPastBtn)}</button>
                </div>
              </div>
              <div class="meta-line">
                <span>${escapeHtml(subParts.join(" • "))}</span>
                <span>✓ ${h.correct_count} | ✕ ${h.wrong_count} | ⏱ ${formatSeconds(h.time_taken_sec || 0)}</span>
              </div>
            </div>`;
        }).join("")
      : `<div class="card empty-state" style="padding:18px">${escapeHtml(tr.noMockHistory)}</div>`;

    els.main.innerHTML = `
      <section class="hero-card" style="padding:15px 18px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
          <div>
            <div style="font-size:0.78rem;opacity:0.9">Welcome,</div>
            <h2 style="margin:0;font-size:1.15rem">${escapeHtml(state.user.display_name)}</h2>
          </div>
          <span class="badge" style="background:rgba(255,255,255,0.22);color:#fff">${escapeHtml(state.user.role.toUpperCase())}</span>
        </div>
        <div class="stats-row">
          <div class="stat-box"><span class="stat-val">${totalVerified}</span><span class="stat-lbl">${escapeHtml(tr.statVerified)}</span></div>
          <div class="stat-box"><span class="stat-val">${testsTaken}</span><span class="stat-lbl">${escapeHtml(tr.statTests)}</span></div>
          <div class="stat-box"><span class="stat-val">${overallPct}</span><span class="stat-lbl">${escapeHtml(tr.statOverallPct)}</span></div>
        </div>
      </section>

      <section>
        <div class="section-header"><h3 class="section-title">${escapeHtml(tr.featuredExamsTitle)}</h3></div>
        <div class="chip-group">
          ${presets.map((f, idx) => `
            <button type="button" class="choice-chip ${mc.exam_category === f.exam_category && mc.exam_name === f.exam_name ? "active" : ""}" data-preset-mock="${idx}">
              ${escapeHtml(f.label)}
            </button>`).join("")}
        </div>
      </section>

      <div class="desktop-grid-2">
        <div>
          <div class="section-header" style="margin-bottom:8px">
            <h2 class="section-title">${escapeHtml(tr.mockSetupTitle)}</h2>
            <span class="badge ${isSchool ? "badge-verified" : "badge-pending"}">${isSchool ? "+1 / 0" : "+1 / -1"}</span>
          </div>
          <div class="info-banner" style="margin-bottom:10px">${escapeHtml(tr.mockSetupDesc)}</div>

          <form class="card" id="mock-setup-form">
            <label class="form-label" style="display:block;margin-bottom:6px">${escapeHtml(tr.mockCategoryLabel)}</label>
            <div class="cat-card-grid">
              <button type="button" class="cat-card ${!isSchool ? "active" : ""}" data-set-cat="competitive">
                <div class="cat-card-title">🏆 Competitive Exam</div>
                <div class="cat-card-sub">Bank, Patwari, JEE, NEET, CTET (+1 / -1)</div>
              </button>
              <button type="button" class="cat-card ${isSchool ? "active" : ""}" data-set-cat="school_exam">
                <div class="cat-card-title">🏫 School Exam</div>
                <div class="cat-card-sub">CBSE, GBSE, RBSE, MPBSE Class 5–12 (+1 / 0)</div>
              </button>
            </div>

            ${!isSchool ? `
              <div class="form-row-2">
                <div class="form-group">
                  <label class="form-label">${escapeHtml(tr.mockExamLabel)}</label>
                  <select class="select" data-mock-field="exam_name">
                    <option value="all">${escapeHtml(tr.allExamsOpt)}</option>
                    ${examList.map((e) => `<option value="${escapeHtml(e)}" ${mc.exam_name === e ? "selected" : ""}>${escapeHtml(e)}</option>`).join("")}
                  </select>
                </div>
                <div class="form-group">
                  <label class="form-label">${escapeHtml(tr.mockStateLabel)}</label>
                  <select class="select" data-mock-field="state_name">
                    <option value="all">${escapeHtml(tr.allStatesOpt)}</option>
                    ${stateList.map((st) => `<option value="${escapeHtml(st)}" ${mc.state_name === st ? "selected" : ""}>${escapeHtml(st)}</option>`).join("")}
                  </select>
                </div>
              </div>
            ` : `
              <div class="form-row-2">
                <div class="form-group">
                  <label class="form-label">${escapeHtml(tr.mockBoardLabel)}</label>
                  <select class="select" data-mock-field="exam_name">
                    <option value="all">${escapeHtml(tr.allBoardsOpt)}</option>
                    ${examList.map((e) => `<option value="${escapeHtml(e)}" ${mc.exam_name === e ? "selected" : ""}>${escapeHtml(e)}</option>`).join("")}
                  </select>
                </div>
                <div class="form-group">
                  <label class="form-label">${escapeHtml(tr.mockClassLabel)}</label>
                  <select class="select" data-mock-field="grade">
                    <option value="all">${escapeHtml(tr.allClassesOpt)}</option>
                    ${classList.map((g) => `<option value="${escapeHtml(g)}" ${mc.grade === g ? "selected" : ""}>${escapeHtml(g)}</option>`).join("")}
                  </select>
                </div>
              </div>
              ${showStream ? `
                <div class="form-group">
                  <label class="form-label">${escapeHtml(tr.mockStreamLabel)}</label>
                  <select class="select" data-mock-field="stream">
                    <option value="all">${escapeHtml(tr.allStreamsOpt)}</option>
                    ${SCHOOL_STREAMS.map((sr) => `<option value="${escapeHtml(sr)}" ${mc.stream === sr ? "selected" : ""}>${escapeHtml(sr)}</option>`).join("")}
                  </select>
                </div>` : ""}
            `}

            <div class="form-row-2">
              <div class="form-group">
                <label class="form-label">${escapeHtml(tr.mockMediumLabel)}</label>
                <select class="select" data-mock-field="medium">
                  <option value="en" ${mc.medium === "en" ? "selected" : ""}>English</option>
                  <option value="hi" ${mc.medium === "hi" ? "selected" : ""}>हिंदी (Hindi)</option>
                  <option value="gu" ${mc.medium === "gu" ? "selected" : ""}>ગુજરાતી (Gujarati)</option>
                </select>
              </div>
              <div class="form-group">
                <label class="form-label">${escapeHtml(tr.mockSubjectLabel)}</label>
                <select class="select" data-mock-field="subject">
                  <option value="all">${escapeHtml(tr.subjects.all)}</option>
                  ${subjectList.map((s) => `<option value="${escapeHtml(s)}" ${mc.subject === s ? "selected" : ""}>${escapeHtml(tr.subjects[s] || s)}</option>`).join("")}
                </select>
              </div>
            </div>

            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.mockTopicLabel)}</label>
              <select class="select" data-mock-field="topic">
                <option value="all">${escapeHtml(tr.allTopicsOpt)}</option>
                ${topicList.map((tp) => `<option value="${escapeHtml(tp)}" ${mc.topic === tp ? "selected" : ""}>${escapeHtml(tp)}</option>`).join("")}
              </select>
            </div>

            <div class="form-group">
              <label class="form-label">${escapeHtml(tr.mockNumQLabel)}</label>
              <div class="chip-group" style="margin-bottom:8px">
                ${[5, 10, 15, 20].map((n) => `
                  <button type="button" class="choice-chip ${mc.num_questions === n ? "active" : ""}" data-mock-num="${n}">${n}</button>
                `).join("")}
                ${matchingCount > 0 ? `<button type="button" class="choice-chip ${mc.num_questions === matchingCount ? "active" : ""}" data-mock-num="${matchingCount}">All (${matchingCount})</button>` : ""}
              </div>
              <input type="number" class="input" id="mock-num-input" min="1" max="100" value="${mc.num_questions}" />
            </div>

            <div class="badge-row" style="margin-bottom:10px">
              <span class="badge ${matchingCount > 0 ? "badge-verified" : "badge-rejected"}">${matchingCount} ${escapeHtml(tr.availablePoolMsg)}</span>
              <span class="badge badge-sky">${escapeHtml(tr.totalMarksMsg)}: ${effectiveQCount}</span>
              <span class="badge badge-primary">⏱ ${effectiveQCount} min max (1 min / Q)</span>
            </div>
            <div style="font-size:0.78rem;color:var(--text-muted);margin-bottom:12px">
              ${escapeHtml(isSchool ? tr.markingSchoolMsg : tr.markingCompMsg)}
            </div>

            <button type="submit" class="btn btn-primary btn-block" ${matchingCount === 0 ? "disabled" : ""}>
              ${escapeHtml(tr.beginMockTest)} (${effectiveQCount} Qs • ${effectiveQCount} Marks)
            </button>
          </form>
        </div>

        <div>
          <div class="section-header" style="margin-bottom:8px">
            <h3 class="section-title">${escapeHtml(tr.mockHistoryTitle)}</h3>
          </div>
          <div class="card" style="margin-bottom:12px;background:linear-gradient(135deg,#eef2ff 0%,#f0f9ff 100%)">
            <div style="font-size:0.78rem;font-weight:700;color:var(--primary);margin-bottom:8px">${escapeHtml(tr.overallPerfTitle)}</div>
            <div class="stats-row">
              <div class="stat-box" style="background:#fff">
                <span class="stat-val" style="color:var(--primary)">${sum.overall_percentage}%</span>
                <span class="stat-lbl" style="color:var(--text-soft)">${escapeHtml(tr.statOverallPct)}</span>
              </div>
              <div class="stat-box" style="background:#fff">
                <span class="stat-val" style="color:var(--emerald)">${sum.total_score} / ${sum.total_marks}</span>
                <span class="stat-lbl" style="color:var(--text-soft)">${escapeHtml(tr.totalScoreLbl)}</span>
              </div>
              <div class="stat-box" style="background:#fff">
                <span class="stat-val" style="color:var(--sky)">${sum.average_percentage}%</span>
                <span class="stat-lbl" style="color:var(--text-soft)">${escapeHtml(tr.avgPctLbl)}</span>
              </div>
            </div>
          </div>
          <div style="max-height:540px;overflow-y:auto">
            ${historyHtml}
          </div>
        </div>
      </div>
    `;
  }

  function renderMockActive(tr) {
    const ms = state.mockSession;
    const q = ms.questions[ms.currentIdx];
    const qState = ms.answersState[q.id] || blankInteractionState();
    const isFlagged = Boolean(ms.flagged[q.id]);
    const isLocked = Boolean(ms.locked[q.id]);
    const qRem = ms.questionTimeLeft[q.id] ?? 60;
    const totalLeft = Math.max(0, ms.questions.length * 60 - ms.elapsedSec);
    const isComp = ms.info.negative_marks_per_wrong > 0;

    const qTimerCls = qRem <= 10 ? "danger" : (qRem <= 20 ? "warn" : "");

    const paletteHtml = ms.questions.map((item, idx) => {
      const answered = isQuestionAnswered(item, ms.answersState[item.id]);
      const flagged = Boolean(ms.flagged[item.id]);
      const locked = Boolean(ms.locked[item.id]);
      const cls = [
        "palette-btn",
        idx === ms.currentIdx ? "current" : "",
        locked ? "locked" : (flagged ? "flagged" : (answered ? "answered" : ""))
      ].filter(Boolean).join(" ");
      return `<button type="button" class="${cls}" data-mock-jump="${idx}">${idx + 1}</button>`;
    }).join("");

    els.main.innerHTML = `
      <div class="mock-topbar">
        <div>
          <strong style="font-size:0.9rem">${escapeHtml(ms.info.exam_name === "all" ? tr.navMock : ms.info.exam_name)}</strong>
          <div style="font-size:0.74rem;color:var(--text-soft)">
            Q ${ms.currentIdx + 1} / ${ms.questions.length} • ${ms.info.total_marks} Marks (${isComp ? "+1 / -1" : "+1 / 0"})
          </div>
        </div>
        <div class="timer-row">
          <span class="timer-pill ${qTimerCls}" id="mock-q-timer-pill" title="${escapeHtml(tr.qTimerLabel)}">⏱ ${formatSeconds(qRem)} / 01:00</span>
          <span class="timer-pill" id="mock-exam-timer-pill" title="${escapeHtml(tr.examTimerLabel)}">${formatSeconds(ms.elapsedSec)} (${formatSeconds(totalLeft)})</span>
        </div>
      </div>
      <div class="q-progress-track">
        <div class="q-progress-fill ${qTimerCls}" id="mock-q-progress" style="width:${Math.round((qRem / 60) * 100)}%"></div>
      </div>

      <div class="mock-runner-layout">
        <div style="display:flex;flex-direction:column;gap:12px">
          ${renderPracticeCard(q, qState, tr, ms.info.medium, state.bilingual, { isMockActive: true, isLocked })}

          <div class="btn-row">
            <button type="button" class="btn btn-outline btn-sm" id="btn-mock-prev" ${ms.currentIdx === 0 ? "disabled" : ""}>${escapeHtml(tr.prevQuestion)}</button>
            <button type="button" class="btn btn-outline btn-sm" id="btn-mock-flag" ${isLocked ? "disabled" : ""}>${escapeHtml(isFlagged ? tr.unflagReview : tr.markForReview)}</button>
            ${ms.currentIdx < ms.questions.length - 1
              ? `<button type="button" class="btn btn-primary btn-sm" style="flex:1" id="btn-mock-next">${escapeHtml(tr.nextQuestion)} →</button>`
              : `<button type="button" class="btn btn-emerald btn-sm" style="flex:1" id="btn-mock-submit">${escapeHtml(tr.submitMockTest)}</button>`}
          </div>
        </div>

        <div class="card" style="padding:14px">
          <div class="section-header" style="margin-bottom:10px">
            <span class="form-label">Question Palette</span>
            <button type="button" class="btn btn-emerald btn-sm" id="btn-mock-submit-top">${escapeHtml(tr.submitMockTest)}</button>
          </div>
          <div class="palette-grid">${paletteHtml}</div>
          <div class="divider"></div>
          <div style="font-size:0.72rem;color:var(--text-soft);display:flex;flex-wrap:wrap;gap:8px">
            <span>🟢 Answered</span>
            <span>🟠 Flagged</span>
            <span>⬜ Pending</span>
            <span>⛔ 1m Expired</span>
          </div>
        </div>
      </div>
    `;
  }

  function formatUserAnswerSummary(q, userAnswer, primary, tr) {
    if (!userAnswer) return tr.notAnswered;
    if (q.qtype === "objective") {
      const idx = userAnswer.selectedIndex;
      if (typeof idx !== "number" || !primary.options[idx]) return tr.notAnswered;
      return `${["A", "B", "C", "D"][idx]}: ${primary.options[idx]}`;
    }
    if (q.qtype === "true_false") {
      if (typeof userAnswer.selectedBool !== "boolean") return tr.notAnswered;
      return userAnswer.selectedBool ? tr.trueLabel : tr.falseLabel;
    }
    if (q.qtype === "one_word" || q.qtype === "fill_blank") {
      return (userAnswer.text || "").trim() || tr.notAnswered;
    }
    if (q.qtype === "matching") {
      const pairs = userAnswer.pairs || {};
      return primary.pairs
        .map((p, i) => `${p.left} ↔ ${primary.pairs[pairs[i]]?.right || "?"}`)
        .join(" | ");
    }
    return tr.notAnswered;
  }

  function renderMockResult(tr) {
    const ms = state.mockSession;
    const res = ms.result;
    const review = ms.review || [];
    const showReview = Boolean(ms.showReview);
    const pct = res.percentage ?? res.accuracy_percent ?? 0;

    const reviewHtml = showReview
      ? review.map((item, idx) => {
          const q = item.question;
          const med = ms.info?.medium || res.medium || state.medium;
          const { primary } = pickQuestionContent(q, med, state.bilingual);
          let ansSummary = "";
          if (q.qtype === "objective") {
            ansSummary = `${["A", "B", "C", "D"][primary.correctIndex]}: ${primary.options[primary.correctIndex]}`;
          } else if (q.qtype === "true_false") {
            ansSummary = primary.correctBool ? tr.trueLabel : tr.falseLabel;
          } else if (q.qtype === "one_word" || q.qtype === "fill_blank") {
            ansSummary = primary.answer;
          } else if (q.qtype === "matching") {
            ansSummary = primary.pairs.map((p) => `${p.left} ↔ ${p.right}`).join(" | ");
          }
          const userAnsSummary = formatUserAnswerSummary(q, item.user_answer, primary, tr);
          const marksTxt = item.marks_awarded > 0 ? `+${item.marks_awarded} Mark` : (item.marks_awarded < 0 ? `${item.marks_awarded} Mark` : (item.answered ? "0 Marks" : tr.skippedLbl));
          const badgeCls = item.is_correct ? "badge-verified" : (item.answered ? "badge-rejected" : "badge-muted");
          const userAnsColor = item.is_correct ? "var(--emerald)" : (item.answered ? "var(--rose)" : "var(--text-soft)");
          return `
            <div class="card" style="padding:14px">
              <div class="badge-row" style="margin-bottom:8px">
                <span class="badge badge-primary">Q${idx + 1}</span>
                <span class="badge ${badgeCls}">${escapeHtml(marksTxt)}</span>
                <span class="badge badge-muted">${escapeHtml(q.topic)}</span>
              </div>
              ${q.image_data ? `<div class="q-image-box"><img src="${escapeHtml(q.image_data)}" alt="Question photo" /></div>` : ""}
              <div style="font-weight:700;font-size:0.95rem;margin-bottom:8px">${escapeHtml(primary.prompt)}</div>
              <div style="font-size:0.84rem;color:${userAnsColor};font-weight:600;margin-bottom:4px">
                ${escapeHtml(tr.yourAnswerIs)}: ${escapeHtml(userAnsSummary)}
              </div>
              <div style="font-size:0.84rem;color:var(--emerald);font-weight:700">
                ${escapeHtml(tr.correctAnswerIs)}: ${escapeHtml(ansSummary)}
              </div>
              ${primary.explanation ? `<div style="font-size:0.8rem;color:var(--text-muted);margin-top:8px;background:var(--bg-shell);padding:10px;border-radius:8px"><strong>${escapeHtml(tr.explanation)}:</strong> ${escapeHtml(primary.explanation)}</div>` : ""}
            </div>`;
        }).join("")
      : "";

    els.main.innerHTML = `
      <div class="score-banner">
        <div style="font-size:0.88rem;font-weight:700;opacity:0.92">${escapeHtml(tr.mockResultTitle)}</div>
        <div class="score-big">${res.score} / ${res.total_marks}</div>
        <div style="font-size:0.92rem;font-weight:700">${escapeHtml(tr.marksScored)} (${pct}%)</div>
        <div style="font-size:0.78rem;opacity:0.9;margin-top:4px">
          ${res.negative_marks_per_wrong > 0 ? "Competitive Exam (+1 Correct, -1 Wrong)" : "School Exam (+1 Correct, 0 Wrong)"}
        </div>
        <div class="stats-row" style="margin-top:14px">
          <div class="stat-box"><span class="stat-val">${res.correct_count}</span><span class="stat-lbl">${escapeHtml(tr.correctLbl)}</span></div>
          <div class="stat-box"><span class="stat-val">${res.wrong_count}</span><span class="stat-lbl">${escapeHtml(tr.wrongLbl)}</span></div>
          <div class="stat-box"><span class="stat-val">${formatSeconds(res.time_taken_sec)}</span><span class="stat-lbl">${escapeHtml(tr.timeTakenLbl)}</span></div>
        </div>
      </div>

      <div class="btn-row">
        <button type="button" class="btn btn-emerald" style="flex:1" id="btn-toggle-review">
          ${escapeHtml(showReview ? tr.hideReviewBtnLabel : tr.reviewBtnLabel)}
        </button>
        <button type="button" class="btn btn-primary" id="btn-mock-restart">${escapeHtml(tr.takeAnotherMock)}</button>
      </div>

      ${showReview ? `
        <div class="section-header" style="margin-top:6px">
          <h3 class="section-title">${escapeHtml(tr.answerReviewTitle)}</h3>
        </div>
        <div class="cards-grid">${reviewHtml}</div>
      ` : ""}
    `;
  }

  function renderPractice() {
    const tr = t();
    const list = state.verifiedQuestions;
    const current = list[state.practiceIdx];
    const exams = [...new Set(state.catalog.map((x) => x.exam_name))];

    const filtersHtml = `
      <div class="filter-bar">
        <select class="select-sm" id="filter-exam">
          <option value="all" ${state.filters.examName === "all" ? "selected" : ""}>${escapeHtml(tr.allExamsOpt)}</option>
          ${exams.map((ex) => `<option value="${escapeHtml(ex)}" ${state.filters.examName === ex ? "selected" : ""}>${escapeHtml(ex)}</option>`).join("")}
        </select>
        <select class="select-sm" id="filter-qtype">
          <option value="all" ${state.filters.qtype === "all" ? "selected" : ""}>${escapeHtml(tr.allTypes)}</option>
          ${["objective", "true_false", "one_word", "fill_blank", "matching"]
            .map((qt) => `<option value="${qt}" ${state.filters.qtype === qt ? "selected" : ""}>${escapeHtml(tr.qtypes[qt])}</option>`)
            .join("")}
        </select>
        <select class="select-sm" id="filter-subject">
          <option value="all" ${state.filters.subject === "all" ? "selected" : ""}>${escapeHtml(tr.subjects.all)}</option>
          ${SUBJECT_LIST
            .map((s) => `<option value="${s}" ${state.filters.subject === s ? "selected" : ""}>${escapeHtml(tr.subjects[s] || s)}</option>`)
            .join("")}
        </select>
        <select class="select-sm" id="filter-medium">
          <option value="all" ${state.filters.mediumFilter === "all" ? "selected" : ""}>${escapeHtml(tr.allMediums)}</option>
          <option value="mine" ${state.filters.mediumFilter === "mine" ? "selected" : ""}>${escapeHtml(tr.myMediumOnly)} (${state.medium.toUpperCase()})</option>
        </select>
      </div>`;

    if (!current) {
      els.main.innerHTML = `${filtersHtml}<div class="card empty-state">${escapeHtml(tr.noQuestionsMatch)}</div>`;
      return;
    }

    els.main.innerHTML = `
      ${filtersHtml}
      <div class="meta-line" style="padding:0 4px">
        <span><strong>${state.practiceIdx + 1}</strong> / ${list.length}</span>
        <span>✓ ${escapeHtml(tr.statuses.verified)}</span>
      </div>
      ${renderPracticeCard(current, state.practiceState, tr, state.medium, state.bilingual)}
      <div class="btn-row">
        <button type="button" class="btn btn-outline" id="btn-prev-q" ${state.practiceIdx === 0 ? "disabled" : ""}>${escapeHtml(tr.prevQuestion)}</button>
        ${!state.practiceState.checked
          ? `<button type="button" class="btn btn-primary" style="flex:1" id="btn-check-q">${escapeHtml(tr.checkAnswer)}</button>`
          : `<button type="button" class="btn btn-emerald" style="flex:1" id="btn-next-q">${escapeHtml(tr.nextQuestion)} →</button>`}
      </div>
    `;
  }

  function renderSubmit() {
    const tr = t();
    const isAdmin = state.user.role === "admin";
    els.main.innerHTML = `
      <div class="section-header">
        <h2 class="section-title">${escapeHtml(tr.submitTabTitle)}</h2>
        <span class="badge badge-primary">+1 Mark</span>
      </div>
      <div class="info-banner">${escapeHtml(tr.submitNotice)}</div>
      <div class="card">
        ${renderQuestionForm(state.submitDraft, tr, {
          isAdmin,
          showAdminPublishToggle: isAdmin,
          adminPublishChecked: isAdmin,
          submitLabel: isAdmin ? tr.verifyPublishBtn : tr.submitForReview
        })}
      </div>
    `;
  }

  function renderMine() {
    const tr = t();
    const cards = state.myQuestions.map((q) => {
      const { primary } = pickQuestionContent(q, state.medium, false);
      const statusCls = q.status === "verified" ? "badge-verified" : q.status === "rejected" ? "badge-rejected" : "badge-pending";
      const canEdit = q.status !== "verified" || state.user.role === "admin";
      return `
        <div class="card">
          <div class="badge-row">
            <span class="badge ${statusCls}">${escapeHtml(tr.statuses[q.status])}</span>
            <span class="badge badge-primary">${escapeHtml(q.exam_name)}${q.grade !== "All" ? ` • ${escapeHtml(q.grade)}` : ""}</span>
            <span class="badge badge-sky">${escapeHtml(tr.subjects[q.subject] || q.subject)}</span>
            <span class="badge badge-muted">${escapeHtml(q.topic)}</span>
            ${q.image_data ? `<span class="badge badge-pending">📷 Photo</span>` : ""}
          </div>
          ${q.image_data ? `<div class="q-image-box"><img src="${escapeHtml(q.image_data)}" alt="Question photo" /></div>` : ""}
          <p class="q-prompt" style="font-size:0.95rem">${escapeHtml(primary?.prompt || "")}</p>
          ${q.admin_note ? `<div class="warn-banner" style="margin-bottom:10px"><strong>${escapeHtml(tr.adminNoteLabel)}:</strong> ${escapeHtml(q.admin_note)}</div>` : ""}
          ${canEdit ? `
            <div class="btn-row">
              <button type="button" class="btn btn-soft btn-sm" data-edit-my="${q.id}">${escapeHtml(tr.editBtn)}</button>
              <button type="button" class="btn btn-outline btn-sm" style="color:var(--rose)" data-delete-my="${q.id}">${escapeHtml(tr.deleteBtn)}</button>
            </div>` : ""}
        </div>`;
    }).join("");

    els.main.innerHTML = `
      <div class="section-header">
        <h2 class="section-title">${escapeHtml(tr.myQuestionsTitle)}</h2>
        <span class="badge badge-muted">${state.myQuestions.length}</span>
      </div>
      ${cards ? `<div class="cards-grid">${cards}</div>` : `<div class="card empty-state">${escapeHtml(tr.noMyQuestions)}</div>`}
    `;
  }

  function renderQuestionPreviewBlocks(q, tr) {
    const blocks = [];
    if (q.image_data) {
      blocks.push(`<div class="q-image-box"><img src="${escapeHtml(q.image_data)}" alt="Photo recognition" /></div>`);
    }
    for (const [lang, label] of [["en", "EN"], ["hi", "हिंदी"], ["gu", "ગુજરાતી"]]) {
      const c = lang === "en" ? q.content_en : (lang === "hi" ? q.content_hi : q.content_gu);
      if (!c) continue;
      let detail = "";
      if (q.qtype === "objective") {
        detail = c.options.map((o, idx) => `<div style="font-size:0.82rem;${idx === c.correctIndex ? "font-weight:700;color:var(--emerald)" : ""}">${["A", "B", "C", "D"][idx]}. ${escapeHtml(o)} ${idx === c.correctIndex ? "✓" : ""}</div>`).join("");
      } else if (q.qtype === "true_false") {
        detail = `<div style="font-size:0.82rem;font-weight:700;color:var(--emerald)">✓ ${c.correctBool ? tr.trueLabel : tr.falseLabel}</div>`;
      } else if (q.qtype === "one_word" || q.qtype === "fill_blank") {
        detail = `<div style="font-size:0.82rem;font-weight:700;color:var(--emerald)">✓ ${escapeHtml(c.answer)}</div>`;
      } else if (q.qtype === "matching") {
        detail = c.pairs.map((p) => `<div style="font-size:0.8rem">${escapeHtml(p.left)} ↔ ${escapeHtml(p.right)}</div>`).join("");
      }
      blocks.push(`
        <div style="background:var(--bg-shell);border-radius:10px;padding:10px;margin-bottom:8px">
          <span class="badge badge-primary" style="margin-bottom:5px">${label}</span>
          <div style="font-weight:700;font-size:0.9rem;margin-bottom:4px">${escapeHtml(c.prompt)}</div>
          ${detail}
          ${c.explanation ? `<div style="font-size:0.78rem;color:var(--text-muted);margin-top:4px">${escapeHtml(tr.explanation)}: ${escapeHtml(c.explanation)}</div>` : ""}
        </div>`);
    }
    return blocks.join("");
  }

  function renderAdmin() {
    const tr = t();
    if (state.user?.role !== "admin") {
      state.tab = "mock";
      renderMock();
      return;
    }

    const sectionTabs = `
      <div class="section-header">
        <h2 class="section-title">${escapeHtml(tr.adminPanelTitle)}</h2>
      </div>
      <div class="seg-tabs">
        <button type="button" class="seg-tab ${state.adminSection === "questions" ? "active" : ""}" data-admin-sec="questions">${escapeHtml(tr.adminTabQuestions)}</button>
        <button type="button" class="seg-tab ${state.adminSection === "users" ? "active" : ""}" data-admin-sec="users">${escapeHtml(tr.adminTabUsers)} (${state.adminUsers.length})</button>
      </div>`;

    if (state.adminSection === "users") {
      const userCards = state.adminUsers.map((u) => {
        const isSelf = u.id === state.user.id;
        return `
          <div class="card">
            <div class="section-header" style="margin-bottom:6px">
              <div>
                <strong>${escapeHtml(u.display_name)}</strong>
                <span style="font-size:0.78rem;color:var(--text-soft)">@${escapeHtml(u.username)}</span>
              </div>
              <div style="display:flex;gap:4px">
                <span class="badge ${u.role === "admin" ? "badge-primary" : "badge-sky"}">${escapeHtml(u.role.toUpperCase())}</span>
                <span class="badge ${u.is_active ? "badge-verified" : "badge-rejected"}">${escapeHtml(u.is_active ? tr.activeBadge : tr.inactiveBadge)}</span>
              </div>
            </div>
            <div class="meta-line" style="margin-bottom:10px">
              <span>📱 ${escapeHtml(u.mobile_number || "—")}</span>
              <span>${escapeHtml(u.preferred_medium.toUpperCase())}</span>
            </div>
            ${!isSelf ? `
              <div class="btn-row">
                <button type="button" class="btn ${u.is_active ? "btn-outline" : "btn-emerald"} btn-sm" data-admin-toggle-user="${u.id}" data-active="${u.is_active ? "1" : "0"}">
                  ${escapeHtml(u.is_active ? tr.deactivateBtn : tr.activateBtn)}
                </button>
                <button type="button" class="btn btn-soft btn-sm" data-admin-edit-user="${u.id}">${escapeHtml(tr.editBtn)}</button>
                <button type="button" class="btn btn-rose btn-sm" data-admin-del-user="${u.id}">${escapeHtml(tr.deleteBtn)}</button>
              </div>` : `<div style="font-size:0.75rem;color:var(--text-soft)">Current logged-in Admin</div>`}
          </div>`;
      }).join("");

      els.main.innerHTML = `
        ${sectionTabs}
        <div><button type="button" class="btn btn-primary" id="btn-admin-add-user">${escapeHtml(tr.adminAddUserBtn)}</button></div>
        <div class="cards-grid">${userCards}</div>
      `;
      return;
    }

    const cards = state.adminQueue.map((q) => `
      <div class="card">
        <div class="badge-row">
          <span class="badge badge-primary">${escapeHtml(q.exam_name)}${q.grade !== "All" ? ` • ${escapeHtml(q.grade)}` : ""}</span>
          <span class="badge badge-sky">${escapeHtml(tr.subjects[q.subject] || q.subject)}</span>
          <span class="badge badge-muted">${escapeHtml(q.topic)}</span>
          <span class="badge badge-muted">${escapeHtml(tr.qtypes[q.qtype] || q.qtype)}</span>
          <span class="badge badge-muted">${escapeHtml(tr.submittedBy)}: ${escapeHtml(q.author_name)}</span>
        </div>
        ${renderQuestionPreviewBlocks(q, tr)}
        ${q.admin_note ? `<div class="warn-banner" style="margin-bottom:8px"><strong>${escapeHtml(tr.adminNoteLabel)}:</strong> ${escapeHtml(q.admin_note)}</div>` : ""}
        <div class="btn-row">
          ${q.status !== "verified" ? `<button type="button" class="btn btn-emerald btn-sm" style="flex:1" data-admin-verify="${q.id}">${escapeHtml(tr.verifyPublishBtn)}</button>` : ""}
          <button type="button" class="btn btn-soft btn-sm" data-admin-edit-verify="${q.id}">${escapeHtml(q.status === "verified" ? tr.editBtn : tr.editVerifyBtn)}</button>
          ${q.status !== "rejected" ? `<button type="button" class="btn btn-outline btn-sm" style="color:var(--amber)" data-admin-reject="${q.id}">${escapeHtml(tr.rejectBtn)}</button>` : ""}
          <button type="button" class="btn btn-rose btn-sm" data-admin-del-q="${q.id}">${escapeHtml(tr.deleteBtn)}</button>
        </div>
      </div>`).join("");

    els.main.innerHTML = `
      ${sectionTabs}
      <div><button type="button" class="btn btn-primary" id="btn-admin-add-q">${escapeHtml(tr.adminAddQuestionBtn)}</button></div>
      <div class="seg-tabs">
        ${["pending", "verified", "rejected"]
          .map((st) => {
            const lbl = st === "pending" ? tr.tabPending : st === "verified" ? tr.tabVerified : tr.tabRejected;
            return `<button type="button" class="seg-tab ${state.adminSubTab === st ? "active" : ""}" data-admin-sub="${st}">${escapeHtml(lbl)}</button>`;
          })
          .join("")}
      </div>
      ${cards ? `<div class="cards-grid">${cards}</div>` : `<div class="card empty-state">${escapeHtml(tr.noQueueItems)}</div>`}
    `;
  }

  function render() {
    renderHeader();
    renderNavBars();
    if (!state.user) {
      renderWelcome();
      return;
    }
    if (state.tab === "mock") renderMock();
    else if (state.tab === "practice") renderPractice();
    else if (state.tab === "submit") renderSubmit();
    else if (state.tab === "mine") renderMine();
    else if (state.tab === "admin") renderAdmin();
    else renderMock();
  }

  // ---- Modals ----
  function openModal(html) {
    els.modalSheet.innerHTML = html;
    els.modalBackdrop.classList.remove("hidden");
  }

  function closeModal() {
    els.modalBackdrop.classList.add("hidden");
    els.modalSheet.innerHTML = "";
  }

  function openAccountModal() {
    const tr = t();
    if (!state.user) return;
    openModal(`
      <div class="section-header">
        <h3 class="section-title">${escapeHtml(state.user.display_name)}</h3>
        <button type="button" class="btn btn-outline btn-sm" id="modal-close">✕</button>
      </div>
      <p style="margin:0 0 12px;color:var(--text-muted);font-size:0.86rem">
        @${escapeHtml(state.user.username)} • <strong>${escapeHtml(state.user.role.toUpperCase())}</strong>
        ${state.user.mobile_number ? ` • 📱 ${escapeHtml(state.user.mobile_number)}` : ""}
      </p>

      <div class="card" style="background:var(--bg-shell);margin-bottom:12px">
        <div class="form-label" style="margin-bottom:8px">${escapeHtml(tr.changePasswordTitle)}</div>
        <div id="modal-otp-banner"></div>
        <form id="modal-change-pw-form">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.mobileLabel)}</label>
            <div style="display:flex;gap:6px">
              <input type="tel" class="input" id="modal-pw-mobile" name="mobile_number" value="${escapeHtml(state.user.mobile_number || "")}" required />
              <button type="button" class="btn btn-soft btn-sm" style="white-space:nowrap" id="btn-modal-send-otp">${escapeHtml(tr.sendOtpBtn)}</button>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.otpCodeLabel)}</label>
            <input type="text" class="input" name="otp_code" maxlength="6" required />
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.newPasswordLabel)}</label>
            <input type="password" class="input" name="new_password" minlength="6" required />
          </div>
          <button type="submit" class="btn btn-primary btn-sm btn-block">${escapeHtml(tr.resetPasswordBtn)}</button>
        </form>
      </div>

      <button type="button" class="btn btn-rose btn-block" id="btn-logout">${escapeHtml(tr.signOut)}</button>
      ${renderServerConfigBlock()}
      <div style="margin-top:12px;text-align:center">
        <a href="privacy-policy.html" target="_blank" style="font-size:0.78rem;color:var(--primary)">${escapeHtml(tr.privacyLink)}</a>
      </div>
    `);
  }

  function openUserFormModal(existingUser = null) {
    const tr = t();
    const isEdit = Boolean(existingUser);
    openModal(`
      <div class="section-header">
        <h3 class="section-title">${escapeHtml(isEdit ? tr.editBtn : tr.adminAddUserBtn)}</h3>
        <button type="button" class="btn btn-outline btn-sm" id="modal-close">✕</button>
      </div>
      <form id="admin-user-form" data-edit-id="${existingUser ? existingUser.id : ""}">
        ${!isEdit ? `
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.usernameLabel)}</label>
            <input type="text" class="input" name="username" required />
          </div>` : ""}
        <div class="form-group">
          <label class="form-label">${escapeHtml(tr.displayNameLabel)}</label>
          <input type="text" class="input" name="display_name" value="${escapeHtml(existingUser?.display_name || "")}" required />
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.mobileLabel)}</label>
            <input type="tel" class="input" name="mobile_number" value="${escapeHtml(existingUser?.mobile_number || "")}" />
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.roleLabel)}</label>
            <select class="select" name="role">
              <option value="student" ${existingUser?.role !== "admin" ? "selected" : ""}>Student</option>
              <option value="admin" ${existingUser?.role === "admin" ? "selected" : ""}>Admin</option>
            </select>
          </div>
        </div>
        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label">${escapeHtml(tr.preferredMediumLabel)}</label>
            <select class="select" name="preferred_medium">
              <option value="en" ${existingUser?.preferred_medium === "en" ? "selected" : ""}>English</option>
              <option value="hi" ${existingUser?.preferred_medium === "hi" ? "selected" : ""}>हिंदी (Hindi)</option>
              <option value="gu" ${existingUser?.preferred_medium === "gu" ? "selected" : ""}>ગુજરાતી (Gujarati)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(isEdit ? "New Password (optional)" : tr.passwordLabel)}</label>
            <input type="password" class="input" name="password" ${isEdit ? "" : "required"} minlength="6" />
          </div>
        </div>
        <button type="submit" class="btn btn-primary btn-block">${escapeHtml(tr.updateResubmit)}</button>
      </form>
    `);
  }

  let modalDraft = null;
  function openEditModal(q, isAdminVerifyMode) {
    const tr = t();
    modalDraft = defaultDraft(q);
    openModal(`
      <div class="section-header">
        <h3 class="section-title">${escapeHtml(isAdminVerifyMode ? tr.editVerifyBtn : tr.editBtn)}</h3>
        <button type="button" class="btn btn-outline btn-sm" id="modal-close">✕</button>
      </div>
      <div id="modal-form-host">
        ${renderQuestionForm(modalDraft, tr, {
          isAdmin: state.user?.role === "admin",
          submitLabel: isAdminVerifyMode ? tr.verifyPublishBtn : tr.updateResubmit
        })}
      </div>
    `);

    const host = document.getElementById("modal-form-host");
    bindDraftEvents(host, () => modalDraft, () => {
      host.innerHTML = renderQuestionForm(modalDraft, tr, {
        isAdmin: state.user?.role === "admin",
        submitLabel: isAdminVerifyMode ? tr.verifyPublishBtn : tr.updateResubmit
      });
    }, async () => {
      const payload = buildPayloadFromDraft(modalDraft);
      if (isAdminVerifyMode) {
        await ApiClient.verifyQuestion(q.id, { action: "verify", admin_note: "", updates: payload });
        showToast(tr.verifiedToast);
      } else {
        await ApiClient.updateQuestion(q.id, payload);
        showToast(state.user.role === "admin" ? tr.verifiedToast : tr.submittedSuccess);
      }
      closeModal();
      await loadAllTabData();
    });
  }

  function bindDraftEvents(container, getDraft, rerenderForm, onSubmit) {
    container.addEventListener("change", async (e) => {
      const draft = getDraft();
      if (e.target.id === "q-photo-file") {
        const file = e.target.files?.[0];
        if (!file) return;
        try {
          draft.image_data = await compressImageFile(file);
          rerenderForm();
        } catch (err) {
          showToast(err.message);
        }
        return;
      }

      const df = e.target.getAttribute("data-draft-field");
      if (df) {
        draft[df] = e.target.value;
        if (df === "exam_category") {
          if (draft.exam_category === "school_exam") {
            draft.exam_name = "CBSE";
            draft.grade = "Class 10";
            draft.stream = "All";
            draft.subject = "science";
          } else {
            draft.exam_name = "General GK";
            draft.state_name = "National";
            draft.grade = "All";
            draft.stream = "All";
            draft.subject = "gk";
          }
        } else if (df === "grade" && isSeniorClass(draft.grade) && (!draft.stream || draft.stream === "All")) {
          draft.stream = "Science";
          draft.subject = "physics";
        } else if (df === "stream") {
          const allowed = getSubjectsForCriteria(draft.exam_category, draft.exam_name, draft.grade, draft.stream);
          if (!allowed.includes(draft.subject)) draft.subject = allowed[0] || "gk";
        }
        rerenderForm();
        return;
      }
      const dr = e.target.getAttribute("data-draft-radio");
      if (dr === "correctIndex") {
        draft.correctIndex = Number(e.target.value);
      }
    });

    container.addEventListener("input", (e) => {
      const draft = getDraft();
      const di = e.target.getAttribute("data-draft-input");
      if (di) {
        draft[di] = e.target.value;
        return;
      }
      const lang = e.target.getAttribute("data-lang");
      const field = e.target.getAttribute("data-field");
      if (!lang || !field) return;
      const target = draft[lang];
      if (field === "prompt" || field === "explanation" || field === "answer" || field === "hint") {
        target[field] = e.target.value;
      } else if (field === "acceptableAnswers") {
        target.acceptableAnswers = e.target.value;
      } else if (field === "option") {
        const idx = Number(e.target.getAttribute("data-idx"));
        target.options[idx] = e.target.value;
      } else if (field === "pair-left" || field === "pair-right") {
        const idx = Number(e.target.getAttribute("data-idx"));
        while (target.pairs.length <= idx) target.pairs.push({ left: "", right: "" });
        if (field === "pair-left") target.pairs[idx].left = e.target.value;
        else target.pairs[idx].right = e.target.value;
      }
    });

    container.addEventListener("click", (e) => {
      const draft = getDraft();
      const langBtn = e.target.closest("[data-draft-lang]");
      if (langBtn) {
        const code = langBtn.getAttribute("data-draft-lang");
        const activeCount = Object.values(draft.langs).filter(Boolean).length;
        if (draft.langs[code] && activeCount <= 1) {
          showToast("At least one language must be selected.");
          return;
        }
        draft.langs[code] = !draft.langs[code];
        rerenderForm();
        return;
      }

      const tfBtn = e.target.closest("[data-draft-tf]");
      if (tfBtn) {
        draft.correctBool = tfBtn.getAttribute("data-draft-tf") === "true";
        rerenderForm();
        return;
      }
      const actBtn = e.target.closest("[data-action]");
      if (actBtn) {
        const act = actBtn.getAttribute("data-action");
        if (act === "add-pair" && draft.pairCount < 6) {
          draft.pairCount += 1;
          rerenderForm();
        } else if (act === "remove-pair" && draft.pairCount > 2) {
          draft.pairCount -= 1;
          rerenderForm();
        } else if (act === "clear-photo") {
          draft.image_data = "";
          rerenderForm();
        }
      }
    });

    container.addEventListener("submit", async (e) => {
      if (e.target.id !== "question-form") return;
      e.preventDefault();
      try {
        await onSubmit();
      } catch (err) {
        showToast(err.message);
      }
    });
  }

  async function finalizeMockSubmission() {
    const ms = state.mockSession;
    if (!ms || ms.result) return;
    const answersPayload = {};
    ms.questions.forEach((q) => {
      const val = toServerAnswerPayload(q, ms.answersState[q.id]);
      if (val !== null) answersPayload[String(q.id)] = val;
    });
    try {
      const res = await ApiClient.submitMockTest(ms.info.id, {
        answers: answersPayload,
        time_taken_sec: ms.elapsedSec
      });
      stopMockTimer();
      ms.result = res.result;
      ms.review = res.review;
      ms.showReview = false; // Show Scorecard first; Review opens on Review button click!
      await loadAllTabData();
    } catch (err) {
      showToast(err.message);
    }
  }

  async function handleSendOtp(mobileInputId, purpose) {
    const inp = document.getElementById(mobileInputId);
    const mobile = (inp?.value || "").trim();
    if (!mobile) {
      showToast("Please enter mobile number first.");
      return;
    }
    try {
      const res = await ApiClient.sendOtp({ mobile_number: mobile, purpose });
      state.otpHint = { mobile: res.mobile_number, purpose, demoOtp: res.demo_otp || null };
      showToast(res.sms_sent ? "OTP sent via SMS!" : `OTP generated${res.demo_otp ? `: ${res.demo_otp}` : ""}`);
      if (!state.user) renderWelcome();
      else {
        const banner = document.getElementById("modal-otp-banner");
        if (banner && res.demo_otp) {
          banner.innerHTML = `<div class="info-banner" style="margin-bottom:8px"><strong>Demo OTP:</strong> <b>${escapeHtml(res.demo_otp)}</b></div>`;
        }
      }
    } catch (err) {
      showToast(err.message);
    }
  }

  // ---- Global Event Delegation ----
  els.btnMedEn.addEventListener("click", () => setMedium("en"));
  els.btnMedHi.addEventListener("click", () => setMedium("hi"));
  els.btnMedGu.addEventListener("click", () => setMedium("gu"));
  els.btnBilingual.addEventListener("click", toggleBilingual);
  els.btnAccount.addEventListener("click", () => openAccountModal());

  els.connBanner.addEventListener("click", async (e) => {
    if (e.target.id === "btn-conn-config") openAccountModal();
    if (e.target.id === "btn-conn-retry") await refreshSessionAndData();
  });

  async function handleNavClick(e) {
    const btn = e.target.closest("[data-tab]");
    if (!btn) return;
    state.tab = btn.getAttribute("data-tab");
    await loadAllTabData();
  }
  els.nav.addEventListener("click", handleNavClick);
  els.desktopNav.addEventListener("click", handleNavClick);

  els.main.addEventListener("click", async (e) => {
    const tr = t();

    // Welcome screen actions
    const authTabBtn = e.target.closest("[data-auth-tab]");
    if (authTabBtn && !state.user) {
      state.authTab = authTabBtn.getAttribute("data-auth-tab");
      state.otpHint = null;
      renderWelcome();
      return;
    }
    if (e.target.id === "btn-send-reg-otp") {
      await handleSendOtp("reg-mobile", "register");
      return;
    }
    if (e.target.id === "btn-send-reset-otp") {
      await handleSendOtp("reset-mobile", "reset_password");
      return;
    }
    if (e.target.id === "btn-save-server") {
      const inp = document.getElementById("input-server-url");
      if (inp) {
        ApiClient.setServerUrl(inp.value);
        ApiClient.setToken("");
        state.user = null;
        showToast("Server URL saved, connecting...");
        await refreshSessionAndData();
      }
      return;
    }
    const demoBtn = e.target.closest("[data-demo-login]");
    if (demoBtn) {
      const [u, p] = demoBtn.getAttribute("data-demo-login").split(":");
      try {
        const res = await ApiClient.login({ username: u, password: p });
        ApiClient.setToken(res.token);
        state.user = res.user;
        state.tab = "mock";
        if (res.user.preferred_medium) {
          state.medium = res.user.preferred_medium;
          state.mockConfig.medium = res.user.preferred_medium;
          localStorage.setItem("examsetu_medium", state.medium);
        }
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    if (!state.user) return;

    // Mock Test Presets & Category Switch
    const catBtn = e.target.closest("[data-set-cat]");
    if (catBtn && state.tab === "mock" && !state.mockSession) {
      const newCat = catBtn.getAttribute("data-set-cat");
      state.mockConfig.exam_category = newCat;
      state.mockConfig.exam_name = "all";
      state.mockConfig.state_name = "all";
      state.mockConfig.grade = "all";
      state.mockConfig.stream = "all";
      state.mockConfig.subject = "all";
      state.mockConfig.topic = "all";
      renderMock();
      return;
    }

    const presetBtn = e.target.closest("[data-preset-mock]");
    if (presetBtn && state._homePresets) {
      const p = state._homePresets[Number(presetBtn.getAttribute("data-preset-mock"))];
      if (p) {
        state.mockSession = null;
        stopMockTimer();
        state.mockConfig.exam_category = p.exam_category;
        state.mockConfig.exam_name = p.exam_name;
        state.mockConfig.state_name = p.state_name;
        state.mockConfig.grade = p.grade;
        state.mockConfig.stream = p.stream;
        state.mockConfig.subject = p.subject;
        state.mockConfig.topic = "all";
        state.mockConfig.num_questions = 10;
        renderMock();
      }
      return;
    }

    const mockNumBtn = e.target.closest("[data-mock-num]");
    if (mockNumBtn && state.tab === "mock" && !state.mockSession) {
      state.mockConfig.num_questions = Number(mockNumBtn.getAttribute("data-mock-num"));
      renderMock();
      return;
    }

    const reviewPastBtn = e.target.closest("[data-review-past]");
    if (reviewPastBtn) {
      const testId = Number(reviewPastBtn.getAttribute("data-review-past"));
      try {
        const detail = await ApiClient.mockTestDetail(testId);
        stopMockTimer();
        state.mockSession = {
          info: {
            id: detail.result.mock_test_id,
            exam_name: detail.result.exam_name,
            medium: detail.result.medium,
            total_marks: detail.result.total_marks,
            negative_marks_per_wrong: detail.result.negative_marks_per_wrong
          },
          questions: [],
          result: detail.result,
          review: detail.review,
          showReview: true
        };
        renderMock();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    // Active Mock Test
    if (state.tab === "mock" && state.mockSession && !state.mockSession.result) {
      const ms = state.mockSession;
      const curQ = ms.questions[ms.currentIdx];
      if (!ms.answersState[curQ.id]) ms.answersState[curQ.id] = blankInteractionState();
      const qState = ms.answersState[curQ.id];
      const isLocked = Boolean(ms.locked[curQ.id]);

      const actionBtn = e.target.closest("[data-action]");
      if (actionBtn && !isLocked) {
        const act = actionBtn.getAttribute("data-action");
        if (act === "pick-option") {
          qState.selectedOption = Number(actionBtn.getAttribute("data-idx"));
          renderMock();
        } else if (act === "pick-tf") {
          qState.selectedBool = actionBtn.getAttribute("data-val") === "true";
          renderMock();
        } else if (act === "show-hint") {
          qState.showHint = true;
          renderMock();
        } else if (act === "pick-left") {
          qState.activeLeft = Number(actionBtn.getAttribute("data-idx"));
          renderMock();
        } else if (act === "pick-right") {
          if (qState.activeLeft === null) return;
          const origRight = Number(actionBtn.getAttribute("data-orig-idx"));
          Object.keys(qState.matchPairs).forEach((k) => {
            if (qState.matchPairs[k] === origRight) delete qState.matchPairs[k];
          });
          qState.matchPairs[qState.activeLeft] = origRight;
          qState.activeLeft = null;
          renderMock();
        } else if (act === "clear-pairs") {
          qState.matchPairs = {};
          qState.activeLeft = null;
          renderMock();
        }
        return;
      }

      const jumpIdx = e.target.closest("[data-mock-jump]");
      if (jumpIdx) {
        ms.currentIdx = Number(jumpIdx.getAttribute("data-mock-jump"));
        renderMock();
        return;
      }
      if (e.target.id === "btn-mock-prev" && ms.currentIdx > 0) {
        ms.currentIdx -= 1;
        renderMock();
        return;
      }
      if (e.target.id === "btn-mock-next" && ms.currentIdx < ms.questions.length - 1) {
        ms.currentIdx += 1;
        renderMock();
        return;
      }
      if (e.target.id === "btn-mock-flag" && !isLocked) {
        ms.flagged[curQ.id] = !ms.flagged[curQ.id];
        renderMock();
        return;
      }
      if (e.target.id === "btn-mock-submit" || e.target.id === "btn-mock-submit-top") {
        if (window.confirm(tr.mockConfirmSubmit)) {
          await finalizeMockSubmission();
        }
        return;
      }
    }

    if (e.target.id === "btn-toggle-review" && state.mockSession?.result) {
      state.mockSession.showReview = !state.mockSession.showReview;
      renderMock();
      return;
    }

    if (e.target.id === "btn-mock-restart") {
      stopMockTimer();
      state.mockSession = null;
      renderMock();
      return;
    }

    // Practice interactions
    const actionBtn = e.target.closest("[data-action]");
    if (actionBtn && state.tab === "practice") {
      const act = actionBtn.getAttribute("data-action");
      if (act === "pick-option") {
        state.practiceState.selectedOption = Number(actionBtn.getAttribute("data-idx"));
        renderPractice();
      } else if (act === "pick-tf") {
        state.practiceState.selectedBool = actionBtn.getAttribute("data-val") === "true";
        renderPractice();
      } else if (act === "show-hint") {
        state.practiceState.showHint = true;
        renderPractice();
      } else if (act === "pick-left") {
        state.practiceState.activeLeft = Number(actionBtn.getAttribute("data-idx"));
        renderPractice();
      } else if (act === "pick-right") {
        if (state.practiceState.activeLeft === null) return;
        const origRight = Number(actionBtn.getAttribute("data-orig-idx"));
        Object.keys(state.practiceState.matchPairs).forEach((k) => {
          if (state.practiceState.matchPairs[k] === origRight) delete state.practiceState.matchPairs[k];
        });
        state.practiceState.matchPairs[state.practiceState.activeLeft] = origRight;
        state.practiceState.activeLeft = null;
        renderPractice();
      } else if (act === "clear-pairs") {
        state.practiceState.matchPairs = {};
        state.practiceState.activeLeft = null;
        renderPractice();
      }
      return;
    }

    if (e.target.id === "btn-check-q") {
      const current = state.verifiedQuestions[state.practiceIdx];
      if (!current) return;
      const result = evaluateAnswer(current, state.practiceState, state.medium);
      if (result === null) {
        showToast("Please select or enter your answer first.");
        return;
      }
      state.practiceState.checked = true;
      state.practiceState.isCorrect = result;
      ApiClient.recordAttempt(current.id, result).then(() => loadAllTabData()).catch(() => {});
      return;
    }

    if (e.target.id === "btn-next-q" && state.verifiedQuestions.length > 0) {
      state.practiceIdx = (state.practiceIdx + 1) % state.verifiedQuestions.length;
      resetPracticeInteraction();
      renderPractice();
      return;
    }

    if (e.target.id === "btn-prev-q" && state.practiceIdx > 0) {
      state.practiceIdx -= 1;
      resetPracticeInteraction();
      renderPractice();
      return;
    }

    // My questions
    const editMyBtn = e.target.closest("[data-edit-my]");
    if (editMyBtn) {
      const q = state.myQuestions.find((x) => x.id === Number(editMyBtn.getAttribute("data-edit-my")));
      if (q) openEditModal(q, false);
      return;
    }
    const delMyBtn = e.target.closest("[data-delete-my]");
    if (delMyBtn) {
      try {
        await ApiClient.deleteQuestion(Number(delMyBtn.getAttribute("data-delete-my")));
        showToast(tr.deletedToast);
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    // Admin actions
    const adminSecBtn = e.target.closest("[data-admin-sec]");
    if (adminSecBtn) {
      state.adminSection = adminSecBtn.getAttribute("data-admin-sec");
      renderAdmin();
      return;
    }
    if (e.target.id === "btn-admin-add-q") {
      state.tab = "submit";
      render();
      return;
    }
    if (e.target.id === "btn-admin-add-user") {
      openUserFormModal(null);
      return;
    }
    const adminSub = e.target.closest("[data-admin-sub]");
    if (adminSub) {
      state.adminSubTab = adminSub.getAttribute("data-admin-sub");
      await loadAllTabData();
      return;
    }
    const verifyBtn = e.target.closest("[data-admin-verify]");
    if (verifyBtn) {
      try {
        await ApiClient.verifyQuestion(Number(verifyBtn.getAttribute("data-admin-verify")), { action: "verify", admin_note: "" });
        showToast(tr.verifiedToast);
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }
    const editVerifyBtn = e.target.closest("[data-admin-edit-verify]");
    if (editVerifyBtn) {
      const q = state.adminQueue.find((x) => x.id === Number(editVerifyBtn.getAttribute("data-admin-edit-verify")));
      if (q) openEditModal(q, q.status !== "verified");
      return;
    }
    const rejectBtn = e.target.closest("[data-admin-reject]");
    if (rejectBtn) {
      const note = window.prompt(tr.rejectReasonPrompt);
      if (!note || !note.trim()) return;
      try {
        await ApiClient.verifyQuestion(Number(rejectBtn.getAttribute("data-admin-reject")), { action: "reject", admin_note: note.trim() });
        showToast(tr.rejectedToast);
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }
    const delQBtn = e.target.closest("[data-admin-del-q]");
    if (delQBtn) {
      if (!window.confirm("Delete this question permanently?")) return;
      try {
        await ApiClient.deleteQuestion(Number(delQBtn.getAttribute("data-admin-del-q")));
        showToast(tr.deletedToast);
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    const toggleUserBtn = e.target.closest("[data-admin-toggle-user]");
    if (toggleUserBtn) {
      const uid = Number(toggleUserBtn.getAttribute("data-admin-toggle-user"));
      const currentlyActive = toggleUserBtn.getAttribute("data-active") === "1";
      try {
        await ApiClient.adminUpdateUser(uid, { is_active: !currentlyActive });
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }
    const editUserBtn = e.target.closest("[data-admin-edit-user]");
    if (editUserBtn) {
      const u = state.adminUsers.find((x) => x.id === Number(editUserBtn.getAttribute("data-admin-edit-user")));
      if (u) openUserFormModal(u);
      return;
    }
    const delUserBtn = e.target.closest("[data-admin-del-user]");
    if (delUserBtn) {
      if (!window.confirm("Delete this user account permanently?")) return;
      try {
        await ApiClient.adminDeleteUser(Number(delUserBtn.getAttribute("data-admin-del-user")));
        showToast(tr.deletedToast);
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
    }
  });

  // Form submissions
  els.main.addEventListener("submit", async (e) => {
    if (e.target.id === "welcome-login-form") {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(e.target).entries());
      try {
        const res = await ApiClient.login(payload);
        ApiClient.setToken(res.token);
        state.user = res.user;
        state.tab = "mock";
        if (res.user.preferred_medium) {
          state.medium = res.user.preferred_medium;
          state.mockConfig.medium = res.user.preferred_medium;
          localStorage.setItem("examsetu_medium", state.medium);
        }
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    if (e.target.id === "welcome-register-form") {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(e.target).entries());
      try {
        const res = await ApiClient.verifyOtpRegister(payload);
        ApiClient.setToken(res.token);
        state.user = res.user;
        state.otpHint = null;
        state.tab = "mock";
        if (res.user.preferred_medium) {
          state.medium = res.user.preferred_medium;
          state.mockConfig.medium = res.user.preferred_medium;
          localStorage.setItem("examsetu_medium", state.medium);
        }
        showToast("Account verified & created!");
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    if (e.target.id === "welcome-reset-form") {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(e.target).entries());
      try {
        const res = await ApiClient.resetPasswordOtp(payload);
        state.otpHint = null;
        state.authTab = "login";
        showToast(res.message || "Password changed! Please sign in.");
        renderWelcome();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    if (e.target.id === "mock-setup-form") {
      e.preventDefault();
      try {
        const res = await ApiClient.startMockTest(state.mockConfig);
        const answersState = {};
        const questionTimeLeft = {};
        res.questions.forEach((q) => {
          answersState[q.id] = blankInteractionState();
          questionTimeLeft[q.id] = 60; // Maximum 1 minute per question
        });
        state.mockSession = {
          info: res.mock_test,
          questions: res.questions,
          currentIdx: 0,
          answersState,
          questionTimeLeft,
          locked: {},
          flagged: {},
          elapsedSec: 0,
          result: null,
          review: null,
          showReview: false
        };
        startMockTimer();
        renderMock();
      } catch (err) {
        showToast(err.message);
      }
    }
  });

  els.main.addEventListener("input", (e) => {
    if (e.target.id === "one-word-input") {
      if (state.tab === "mock" && state.mockSession && !state.mockSession.result) {
        const curQ = state.mockSession.questions[state.mockSession.currentIdx];
        if (!state.mockSession.locked[curQ.id]) {
          if (!state.mockSession.answersState[curQ.id]) state.mockSession.answersState[curQ.id] = blankInteractionState();
          state.mockSession.answersState[curQ.id].oneWordText = e.target.value;
        }
      } else {
        state.practiceState.oneWordText = e.target.value;
      }
    } else if (e.target.id === "mock-num-input") {
      const val = Number(e.target.value);
      if (Number.isInteger(val) && val >= 1 && val <= 100) {
        state.mockConfig.num_questions = val;
      }
    }
  });

  els.main.addEventListener("change", async (e) => {
    const mockField = e.target.getAttribute("data-mock-field");
    if (mockField) {
      state.mockConfig[mockField] = e.target.value;
      if (mockField === "grade" && !isSeniorClass(e.target.value)) {
        state.mockConfig.stream = "all";
      }
      renderMock();
      return;
    }
    if (e.target.id === "filter-exam") {
      state.filters.examName = e.target.value;
      state.practiceIdx = 0;
      resetPracticeInteraction();
      await loadAllTabData();
    } else if (e.target.id === "filter-qtype") {
      state.filters.qtype = e.target.value;
      state.practiceIdx = 0;
      resetPracticeInteraction();
      await loadAllTabData();
    } else if (e.target.id === "filter-subject") {
      state.filters.subject = e.target.value;
      state.practiceIdx = 0;
      resetPracticeInteraction();
      await loadAllTabData();
    } else if (e.target.id === "filter-medium") {
      state.filters.mediumFilter = e.target.value;
      state.practiceIdx = 0;
      resetPracticeInteraction();
      await loadAllTabData();
    }
  });

  bindDraftEvents(
    els.main,
    () => state.submitDraft,
    () => {
      if (state.tab === "submit") renderSubmit();
    },
    async () => {
      const tr = t();
      const payload = buildPayloadFromDraft(state.submitDraft);
      const chkDirect = document.getElementById("chk-publish-direct");
      if (chkDirect?.checked) payload.publish_immediately = true;
      await ApiClient.createQuestion(payload);
      state.submitDraft = defaultDraft();
      showToast(payload.publish_immediately ? tr.verifiedToast : tr.submittedSuccess);
      state.tab = payload.publish_immediately ? "practice" : "mine";
      await loadAllTabData();
    }
  );

  // Modal listeners
  els.modalBackdrop.addEventListener("click", (e) => {
    if (e.target === els.modalBackdrop || e.target.id === "modal-close") closeModal();
  });

  els.modalSheet.addEventListener("click", async (e) => {
    if (e.target.id === "btn-modal-send-otp") {
      await handleSendOtp("modal-pw-mobile", "reset_password");
      return;
    }
    if (e.target.id === "btn-logout") {
      await ApiClient.logout().catch(() => {});
      ApiClient.setToken("");
      stopMockTimer();
      state.mockSession = null;
      state.user = null;
      state.authTab = "login";
      closeModal();
      await loadAllTabData();
      return;
    }
    if (e.target.id === "btn-save-server") {
      const inp = document.getElementById("input-server-url");
      if (inp) {
        ApiClient.setServerUrl(inp.value);
        ApiClient.setToken("");
        state.user = null;
        showToast("Server URL saved, connecting...");
        await refreshSessionAndData();
      }
    }
  });

  els.modalSheet.addEventListener("submit", async (e) => {
    if (e.target.id === "modal-change-pw-form") {
      e.preventDefault();
      const payload = Object.fromEntries(new FormData(e.target).entries());
      try {
        const res = await ApiClient.resetPasswordOtp(payload);
        ApiClient.setToken("");
        state.user = null;
        state.authTab = "login";
        closeModal();
        showToast(res.message || "Password changed! Please sign in again.");
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
      return;
    }

    if (e.target.id === "admin-user-form") {
      e.preventDefault();
      const editId = e.target.getAttribute("data-edit-id");
      const payload = Object.fromEntries(new FormData(e.target).entries());
      if (editId && !payload.password) delete payload.password;
      try {
        if (editId) {
          await ApiClient.adminUpdateUser(Number(editId), payload);
        } else {
          await ApiClient.adminCreateUser(payload);
        }
        closeModal();
        showToast("User saved!");
        await loadAllTabData();
      } catch (err) {
        showToast(err.message);
      }
    }
  });

  if ("serviceWorker" in navigator && !ApiClient.isBundledAppOrigin()) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }

  resetPracticeInteraction();
  refreshSessionAndData();
})();
