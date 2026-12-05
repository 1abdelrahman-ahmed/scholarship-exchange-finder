/**
 * Scholarship Finder - Client-side Application
 * Human-AI Interaction (HAI) Principle: Transparency
 */

// State Management
const STATE = {
  currentView: 'welcome-view',
  profile: null,
  chatHistory: [],
  scholarships: [],
  latestMatchingResults: [],
  apiHealth: null,
  isSendingMessage: false
};

const STORAGE_KEY = 'scholarship_finder_profile';

// ==========================================================================
// INITIALIZATION
// ==========================================================================
document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initProfileForm();
  initChat();
  initExplorerFilters();
  initModal();
  checkApiHealth();
  loadSavedProfile();
});

// ==========================================================================
// NAVIGATION & VIEW SWITCHING
// ==========================================================================
function initNavigation() {
  const navButtons = document.querySelectorAll('.nav-item');
  navButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const targetView = btn.getAttribute('data-view');
      switchView(targetView);
      // Close mobile drawer if open
      document.getElementById('sidebar').classList.remove('mobile-open');
    });
  });

  // Welcome Screen CTA Buttons
  document.getElementById('welcomeCreateProfileBtn')?.addEventListener('click', () => {
    switchView('profile-view');
  });

  document.getElementById('welcomeExploreBtn')?.addEventListener('click', () => {
    switchView('opportunities-view');
  });

  // Mobile menu toggle
  document.getElementById('mobileMenuBtn')?.addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('mobile-open');
  });

  document.getElementById('mobileCloseBtn')?.addEventListener('click', () => {
    document.getElementById('sidebar').classList.remove('mobile-open');
  });

  document.getElementById('headerProfileBtn')?.addEventListener('click', () => {
    switchView('profile-view');
  });

  document.getElementById('chatBannerProfileBtn')?.addEventListener('click', () => {
    switchView('profile-view');
  });
}

function switchView(viewId) {
  STATE.currentView = viewId;

  // Update tab buttons
  document.querySelectorAll('.nav-item').forEach(btn => {
    const isTarget = btn.getAttribute('data-view') === viewId;
    btn.classList.toggle('active', isTarget);
    btn.setAttribute('aria-selected', isTarget ? 'true' : 'false');
  });

  // Update view visibility
  document.querySelectorAll('.content-view').forEach(view => {
    view.classList.toggle('active', view.id === viewId);
  });

  // Trigger view-specific refreshes
  if (viewId === 'opportunities-view') {
    fetchMatchingOpportunities();
  } else if (viewId === 'assistant-view') {
    updateChatProfileContext();
    scrollChatToBottom(false);
  }
}

// ==========================================================================
// API HEALTH & STATUS CHECK
// ==========================================================================
async function checkApiHealth() {
  const statusDot = document.getElementById('apiStatusDot');
  const statusText = document.getElementById('apiStatusText');
  const statsTotal = document.getElementById('statsTotalCount');
  const navCount = document.getElementById('navTotalCount');
  const chatModelName = document.getElementById('chatModelName');

  try {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error('API offline');
    const data = await res.json();
    STATE.apiHealth = data;

    statusDot.classList.add('online');
    statusText.textContent = data.groq_configured 
      ? `Online (Groq: ${data.groq_model || 'Active'})` 
      : 'Online (Engine Fallback)';

    if (statsTotal) statsTotal.textContent = data.total_scholarships || '14';
    if (navCount) navCount.textContent = data.total_scholarships || '14';
    if (chatModelName) {
      chatModelName.textContent = data.groq_configured 
        ? `${data.groq_model || 'Groq AI'}` 
        : 'Rule-Based Deterministic Engine';
    }
  } catch (err) {
    statusDot.classList.remove('online');
    statusText.textContent = 'API Disconnected';
    showToast('Failed to connect to backend server. Make sure it is running.', 'error');
  }
}

// ==========================================================================
// PROFILE FORM & LOCAL STORAGE MANAGEMENT
// ==========================================================================
function initProfileForm() {
  const form = document.getElementById('studentProfileForm');
  const saveBtn = document.getElementById('saveProfileBtn');
  const loadSampleBtn = document.getElementById('loadSampleProfileBtn');
  const findMatchesBtn = document.getElementById('findMatchesBtn');

  // English radio conditional display
  const englishRadios = document.querySelectorAll('input[name="hasEnglishTest"]');
  englishRadios.forEach(radio => {
    radio.addEventListener('change', () => {
      const showDetails = radio.value === 'yes';
      document.getElementById('englishDetailsGroup').style.display = showDetails ? 'block' : 'none';
      calculateProfileCompleteness();
    });
  });

  // Real-time input updates for completeness calculation
  form.addEventListener('input', () => {
    calculateProfileCompleteness();
  });

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    if (validateProfileForm()) {
      saveProfile();
    }
  });

  saveBtn?.addEventListener('click', () => {
    if (validateProfileForm()) {
      saveProfile();
    }
  });

  loadSampleBtn?.addEventListener('click', loadSampleEgyptianStudentProfile);

  findMatchesBtn?.addEventListener('click', () => {
    if (validateProfileForm()) {
      saveProfile();
      switchView('opportunities-view');
    }
  });
}

function validateProfileForm() {
  let isValid = true;
  clearFieldErrors();

  const nationality = document.getElementById('nationality').value.trim();
  const academicStatus = document.getElementById('academicStatus').value;
  const targetDegree = document.getElementById('targetDegree').value;
  const fieldOfStudy = document.getElementById('fieldOfStudy').value.trim();
  const gpaInput = document.getElementById('gpa').value.trim();
  const gpaScale = parseFloat(document.getElementById('gpaScale').value);
  const ageInput = document.getElementById('age').value.trim();

  // Nationality
  if (!nationality) {
    showFieldError('nationalityError', 'Please select your country of citizenship.');
    isValid = false;
  }

  // Academic Status
  if (!academicStatus) {
    showFieldError('academicStatusError', 'Please select your academic status.');
    isValid = false;
  }

  // Target Degree
  if (!targetDegree) {
    showFieldError('targetDegreeError', 'Please select your target degree level.');
    isValid = false;
  }

  // Field of Study
  if (!fieldOfStudy) {
    showFieldError('fieldOfStudyError', 'Field of study is required for accurate matching.');
    isValid = false;
  }

  // GPA & Scale Validation
  if (!gpaInput) {
    showFieldError('gpaError', 'GPA is required to evaluate eligibility thresholds.');
    isValid = false;
  } else {
    const gpa = parseFloat(gpaInput);
    if (isNaN(gpa) || gpa < 0 || gpa > gpaScale) {
      showFieldError('gpaError', `GPA must be between 0 and ${gpaScale} for the selected scale.`);
      isValid = false;
    }
  }

  // Age validation if provided
  if (ageInput) {
    const age = parseInt(ageInput, 10);
    if (isNaN(age) || age < 15 || age > 80) {
      showFieldError('ageError', 'Please enter a valid age between 15 and 80.');
      isValid = false;
    }
  }

  // English score validation if test is Yes
  const hasEnglish = document.querySelector('input[name="hasEnglishTest"]:checked')?.value === 'yes';
  if (hasEnglish) {
    const scoreInput = document.getElementById('englishTestScore').value.trim();
    const testType = document.getElementById('englishTestType').value;
    if (scoreInput) {
      const score = parseFloat(scoreInput);
      if (testType === 'IELTS' && (score < 0 || score > 9.0)) {
        showFieldError('englishScoreError', 'IELTS band score must be between 0.0 and 9.0.');
        isValid = false;
      } else if (testType === 'TOEFL' && (score < 0 || score > 120)) {
        showFieldError('englishScoreError', 'TOEFL iBT score must be between 0 and 120.');
        isValid = false;
      }
    }
  }

  if (!isValid) {
    showToast('Please fix the highlighted errors before saving.', 'error');
  }

  return isValid;
}

function showFieldError(elementId, message) {
  const el = document.getElementById(elementId);
  if (el) el.textContent = message;
}

function clearFieldErrors() {
  document.querySelectorAll('.field-error').forEach(el => el.textContent = '');
}

function getFormData() {
  const preferredCountries = Array.from(
    document.querySelectorAll('input[name="preferredCountries"]:checked')
  ).map(cb => cb.value);

  const hasEnglish = document.querySelector('input[name="hasEnglishTest"]:checked')?.value === 'yes';
  const gpaVal = document.getElementById('gpa').value.trim();
  const ageVal = document.getElementById('age').value.trim();
  const gradVal = document.getElementById('graduationYear').value.trim();
  const scoreVal = document.getElementById('englishTestScore').value.trim();

  return {
    full_name: document.getElementById('fullName').value.trim() || null,
    nationality: document.getElementById('nationality').value,
    age: ageVal ? parseInt(ageVal, 10) : null,
    academic_status: document.getElementById('academicStatus').value || null,
    has_work_experience: document.querySelector('input[name="hasWorkExperience"]:checked')
      ? document.querySelector('input[name="hasWorkExperience"]:checked').value === 'yes'
      : null,
    current_education_level: document.getElementById('currentEducationLevel').value || null,
    target_degree: document.getElementById('targetDegree').value || "Master's",
    field_of_study: document.getElementById('fieldOfStudy').value.trim() || null,
    graduation_year: gradVal ? parseInt(gradVal, 10) : null,
    gpa: gpaVal ? parseFloat(gpaVal) : null,
    gpa_scale: parseFloat(document.getElementById('gpaScale').value) || 4.0,
    has_english_test: hasEnglish,
    english_test_type: hasEnglish ? document.getElementById('englishTestType').value : null,
    english_test_score: (hasEnglish && scoreVal) ? parseFloat(scoreVal) : null,
    english_test_date: (hasEnglish && document.getElementById('englishTestDate').value) || null,
    preferred_countries: preferredCountries,
    preferred_fields: [document.getElementById('fieldOfStudy').value.trim()].filter(Boolean),
    funding_preference: document.getElementById('fundingPreference').value || 'Any',
    preferred_degree_level: document.getElementById('preferredDegreeLevel').value || null
  };
}

function saveProfile() {
  const profileData = getFormData();
  STATE.profile = profileData;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(profileData));
  
  updateProfileCompletenessUI(calculateProfileCompleteness());
  updateSidebarWidget();
  updateChatProfileContext();

  showToast('Academic profile saved securely in your browser!', 'success');
}

function loadSavedProfile() {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (!saved) {
    updateProfileCompletenessUI(0, ['Nationality', 'Academic Status', 'Work Experience Info', 'Target Degree', 'Field of Study', 'GPA']);
    updateSidebarWidget();
    return;
  }

  try {
    const data = JSON.parse(saved);
    STATE.profile = data;
    populateFormWithData(data);
    calculateProfileCompleteness();
    updateSidebarWidget();
  } catch (err) {
    console.error('Error loading saved profile:', err);
  }
}

function populateFormWithData(data) {
  if (data.full_name) document.getElementById('fullName').value = data.full_name;
  if (data.nationality) document.getElementById('nationality').value = data.nationality;
  if (data.age) document.getElementById('age').value = data.age;
  if (data.academic_status) document.getElementById('academicStatus').value = data.academic_status;
  if (data.has_work_experience !== null && data.has_work_experience !== undefined) {
    document.getElementById(data.has_work_experience ? 'workExperienceYes' : 'workExperienceNo').checked = true;
  }
  if (data.current_education_level) document.getElementById('currentEducationLevel').value = data.current_education_level;
  if (data.target_degree) document.getElementById('targetDegree').value = data.target_degree;
  if (data.field_of_study) document.getElementById('fieldOfStudy').value = data.field_of_study;
  if (data.graduation_year) document.getElementById('graduationYear').value = data.graduation_year;
  if (data.gpa !== null && data.gpa !== undefined) document.getElementById('gpa').value = data.gpa;
  if (data.gpa_scale) document.getElementById('gpaScale').value = Number(data.gpa_scale).toFixed(1);

  // English proficiency
  if (data.has_english_test) {
    document.getElementById('englishYes').checked = true;
    document.getElementById('englishDetailsGroup').style.display = 'block';
    if (data.english_test_type) document.getElementById('englishTestType').value = data.english_test_type;
    if (data.english_test_score !== null && data.english_test_score !== undefined) {
      document.getElementById('englishTestScore').value = data.english_test_score;
    }
    if (data.english_test_date) document.getElementById('englishTestDate').value = data.english_test_date;
  } else {
    document.getElementById('englishNo').checked = true;
    document.getElementById('englishDetailsGroup').style.display = 'none';
  }

  // Preferences
  if (Array.isArray(data.preferred_countries)) {
    document.querySelectorAll('input[name="preferredCountries"]').forEach(cb => {
      cb.checked = data.preferred_countries.includes(cb.value);
    });
  }
  if (data.funding_preference) document.getElementById('fundingPreference').value = data.funding_preference;
  if (data.preferred_degree_level) document.getElementById('preferredDegreeLevel').value = data.preferred_degree_level;
}

function loadSampleEgyptianStudentProfile() {
  const sample = {
    full_name: "Abdelrahman Ahmed",
    nationality: "Egyptian",
    age: 23,
    academic_status: "Graduated",
    has_work_experience: null,
    current_education_level: "Bachelor's",
    target_degree: "Master's",
    field_of_study: "Computer Science",
    graduation_year: 2024,
    gpa: 3.65,
    gpa_scale: 4.0,
    has_english_test: true,
    english_test_type: "IELTS",
    english_test_score: 7.0,
    english_test_date: "2024-05-15",
    preferred_countries: ["Germany", "United Kingdom", "Sweden"],
    preferred_fields: ["Computer Science"],
    funding_preference: "Fully Funded",
    preferred_degree_level: "Master's"
  };

  populateFormWithData(sample);
  STATE.profile = sample;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(sample));
  calculateProfileCompleteness();
  updateSidebarWidget();
  updateChatProfileContext();
  showToast('Loaded sample profile: Abdelrahman Ahmed - Egyptian Computer Science Graduate (GPA 3.65, IELTS 7.0)', 'success');
}

function calculateProfileCompleteness() {
  const profile = getFormData();
  const criteria = [
    { name: 'Nationality', met: Boolean(profile.nationality) },
    { name: 'Academic Status', met: Boolean(profile.academic_status) },
    { name: 'Work Experience Info', met: profile.has_work_experience !== null },
    { name: 'Target Degree', met: Boolean(profile.target_degree) },
    { name: 'Field of Study', met: Boolean(profile.field_of_study) },
    { name: 'GPA', met: profile.gpa !== null && !isNaN(profile.gpa) },
    { name: 'English Test Info', met: profile.has_english_test !== null },
    { name: 'Preferred Countries', met: profile.preferred_countries.length > 0 },
  ];

  const metCount = criteria.filter(c => c.met).length;
  const pct = Math.round((metCount / criteria.length) * 100);
  const missing = criteria.filter(c => !c.met).map(c => c.name);

  updateProfileCompletenessUI(pct, missing);
  return pct;
}

function updateProfileCompletenessUI(pct, missing = []) {
  const badge = document.getElementById('profileScoreBadge');
  const fill = document.getElementById('profileProgressFill');
  const hint = document.getElementById('profileCompletionHint');
  const missingContainer = document.getElementById('missingFieldsContainer');

  if (badge) badge.textContent = `${pct}% Completed`;
  if (fill) fill.style.width = `${pct}%`;

  if (hint) {
    if (pct === 100) {
      hint.textContent = 'All primary matching fields are completed!';
    } else {
      hint.textContent = 'Missing fields cause opportunities to be marked as Potentially Eligible.';
    }
  }

  if (missingContainer) {
    missingContainer.innerHTML = '';
    if (missing.length > 0 && pct < 100) {
      missing.forEach(field => {
        const chip = document.createElement('span');
        chip.className = 'missing-chip';
        chip.innerHTML = `⚠️ Missing: ${field}`;
        missingContainer.appendChild(chip);
      });
    }
  }
}

function updateSidebarWidget() {
  const fill = document.getElementById('sidebarProgressFill');
  const pctText = document.getElementById('sidebarProfilePct');
  const nameText = document.getElementById('sidebarProfileName');
  const statusText = document.getElementById('sidebarProfileStatus');
  const pillBadge = document.getElementById('profilePillBadge');

  if (!STATE.profile || !STATE.profile.nationality) {
    if (fill) fill.style.width = '0%';
    if (pctText) pctText.textContent = '0%';
    if (nameText) nameText.textContent = 'Unsaved Profile';
    if (statusText) {
      statusText.textContent = 'Incomplete';
      statusText.style.color = '#fde047';
    }
    if (pillBadge) pillBadge.textContent = 'New';
    return;
  }

  const pct = calculateProfileCompleteness();
  if (fill) fill.style.width = `${pct}%`;
  if (pctText) pctText.textContent = `${pct}%`;
  if (nameText) nameText.textContent = STATE.profile.full_name || `${STATE.profile.nationality} Student`;
  
  if (statusText) {
    if (pct >= 85) {
      statusText.textContent = 'Verified Ready';
      statusText.style.color = '#86efac';
      statusText.style.backgroundColor = 'rgba(22, 101, 52, 0.3)';
    } else {
      statusText.textContent = 'Partial';
      statusText.style.color = '#fde047';
      statusText.style.backgroundColor = 'rgba(234, 179, 8, 0.2)';
    }
  }
  if (pillBadge) pillBadge.textContent = `${pct}%`;
}

// ==========================================================================
// OPPORTUNITIES EXPLORER & MATCHING ENGINE CALL
// ==========================================================================
async function fetchMatchingOpportunities() {
  const grid = document.getElementById('opportunitiesGrid');
  const countSummary = document.getElementById('explorerCountSummary');
  
  grid.innerHTML = `
    <div class="grid-loading-spinner">
      <div class="spinner"></div>
      <span>Evaluating scholarship rules against profile...</span>
    </div>
  `;

  const profile = STATE.profile || getFormData();
  const searchInput = document.getElementById('explorerSearchInput').value.trim();
  const countryFilter = document.getElementById('explorerCountryFilter').value;
  const fundingFilter = document.getElementById('explorerFundingFilter').value;
  const degreeFilter = document.getElementById('explorerDegreeFilter').value;

  try {
    const res = await fetch('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        profile: profile,
        query: searchInput || null,
        country_filter: countryFilter !== 'All' ? countryFilter : null,
        funding_filter: fundingFilter !== 'Any' ? fundingFilter : null,
        degree_filter: degreeFilter !== 'All' ? degreeFilter : null
      })
    });

    if (!res.ok) throw new Error('Failed to evaluate scholarships');
    const data = await res.json();
    STATE.latestMatchingResults = data.results;

    renderOpportunityCards(data.results);
    renderCountSummary(data);
  } catch (err) {
    grid.innerHTML = `
      <div class="empty-side-state" style="grid-column: 1 / -1; padding: 40px;">
        <p style="color: #dc2626; font-weight: 600;">Error evaluating scholarships: ${err.message}</p>
        <button class="btn btn-outline btn-sm" onclick="fetchMatchingOpportunities()" style="margin-top: 12px;">Retry</button>
      </div>
    `;
  }
}

function renderCountSummary(data) {
  const countSummary = document.getElementById('explorerCountSummary');
  if (!countSummary) return;

  countSummary.innerHTML = `
    <span class="status-chip chip-eligible">✅ ${data.eligible_count} Eligible</span>
    <span class="status-chip chip-potential">⚠️ ${data.potentially_eligible_count} Potentially Eligible</span>
    <span class="status-chip chip-ineligible">❌ ${data.not_eligible_count} Ineligible</span>
  `;
}

function renderOpportunityCards(results) {
  const grid = document.getElementById('opportunitiesGrid');
  grid.innerHTML = '';

  if (!results || results.length === 0) {
    grid.innerHTML = `
      <div class="empty-side-state" style="grid-column: 1 / -1; padding: 48px 20px;">
        <p style="font-size: 1.1rem; font-weight: 700; color: var(--navy-800); margin-bottom: 6px;">No matching opportunities found</p>
        <p style="color: #64748b; font-size: 0.9rem;">Try loosening your search filters or broadening your preferred fields.</p>
      </div>
    `;
    return;
  }

  results.forEach(item => {
    const card = document.createElement('div');
    card.className = 'opportunity-card';

    // Status chips
    let statusClass = 'chip-potential';
    let statusIcon = '⚠️';
    if (item.eligibility_status === 'Eligible') {
      statusClass = 'chip-eligible';
      statusIcon = '✅';
    } else if (item.eligibility_status === 'Not Eligible') {
      statusClass = 'chip-ineligible';
      statusIcon = '❌';
    }

    const dataStatusChip = item.scholarship_data_status === 'illustrative'
      ? `<span class="status-chip chip-illustrative" title="Synthetic testing opportunity">Demo / Illustrative</span>`
      : `<span class="status-chip chip-official" title="Verified against official university/government website">Verified Official</span>`;

    // Criteria preview
    const bd = item.criteria_breakdown || {};
    const gpaStatus = bd.gpa ? bd.gpa.status : 'Unknown';
    const langStatus = bd.english_requirement ? bd.english_requirement.status : 'Unknown';

    card.innerHTML = `
      <div class="opportunity-card-header">
        <div class="card-badge-row">
          <span class="status-chip ${statusClass}">${statusIcon} ${item.eligibility_status}</span>
          ${dataStatusChip}
          <span class="status-chip chip-score" title="Deterministic alignment score (NOT admission probability)">Alignment: ${item.preference_score}</span>
        </div>
        <h3 class="card-title">${escapeHtml(item.scholarship_name)}</h3>
        <p class="card-institution">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M12 21s-8-4.5-8-11.8A8 8 0 0 1 12 2a8 8 0 0 1 8 7.2c0 7.3-8 11.8-8 11.8z"/>
            <circle cx="12" cy="10" r="3"/>
          </svg>
          ${escapeHtml(item.university)} &bull; <strong>${escapeHtml(item.country)}</strong>
        </p>
      </div>

      <div class="card-body">
        <p class="card-description">${escapeHtml(item.description)}</p>

        <div class="card-criteria-summary">
          <div class="criteria-summary-item ${gpaStatus === 'Match' ? 'match' : (gpaStatus === 'No Match' ? 'unmet' : 'unknown')}">
            <span>${gpaStatus === 'Match' ? '✓' : (gpaStatus === 'No Match' ? '✕' : '?')}</span>
            <span>GPA Requirement: <strong>${gpaStatus}</strong> (${escapeHtml(bd.gpa?.details || '')})</span>
          </div>
          <div class="criteria-summary-item ${langStatus === 'Match' ? 'match' : (langStatus === 'No Match' ? 'unmet' : 'unknown')}">
            <span>${langStatus === 'Match' ? '✓' : (langStatus === 'No Match' ? '✕' : '?')}</span>
            <span>Language Test: <strong>${langStatus}</strong> (${escapeHtml(bd.english_requirement?.details || '')})</span>
          </div>
        </div>
      </div>

      <div class="card-footer">
        <button class="btn btn-outline btn-sm inspect-btn" data-id="${item.scholarship_id}">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="16" x2="12" y2="12"/>
            <line x1="12" y1="8" x2="12.01" y2="8"/>
          </svg>
          <span>Inspect Breakdown</span>
        </button>

        ${item.official_source ? `
          <a href="${item.official_source}" target="_blank" rel="noopener noreferrer" class="card-source-link">
            <span>Official Portal</span>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>
              <polyline points="15 3 21 3 21 9"/>
            </svg>
          </a>
        ` : `
          <span style="font-size: 0.75rem; color: #94a3b8;">Synthetic Test Data</span>
        `}
      </div>
    `;

    card.querySelector('.inspect-btn').addEventListener('click', () => {
      openTransparencyModal(item);
    });

    grid.appendChild(card);
  });
}

function initExplorerFilters() {
  const searchInput = document.getElementById('explorerSearchInput');
  const countrySelect = document.getElementById('explorerCountryFilter');
  const fundingSelect = document.getElementById('explorerFundingFilter');
  const degreeSelect = document.getElementById('explorerDegreeFilter');
  const resetBtn = document.getElementById('resetExplorerFiltersBtn');

  let debounceTimer;
  searchInput?.addEventListener('input', () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(fetchMatchingOpportunities, 250);
  });

  countrySelect?.addEventListener('change', fetchMatchingOpportunities);
  fundingSelect?.addEventListener('change', fetchMatchingOpportunities);
  degreeSelect?.addEventListener('change', fetchMatchingOpportunities);

  resetBtn?.addEventListener('click', () => {
    if (searchInput) searchInput.value = '';
    if (countrySelect) countrySelect.value = 'All';
    if (fundingSelect) fundingSelect.value = 'Any';
    if (degreeSelect) degreeSelect.value = 'All';
    fetchMatchingOpportunities();
  });
}

// ==========================================================================
// TRANSPARENCY BREAKDOWN MODAL
// ==========================================================================
function initModal() {
  const modal = document.getElementById('transparencyModal');
  const closeBtn = document.getElementById('closeModalBtn');
  const closeActionBtn = document.getElementById('modalCloseActionBtn');

  const hideModal = () => {
    modal.style.display = 'none';
  };

  closeBtn?.addEventListener('click', hideModal);
  closeActionBtn?.addEventListener('click', hideModal);
  modal?.addEventListener('click', (e) => {
    if (e.target === modal) hideModal();
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && modal.style.display !== 'none') {
      hideModal();
    }
  });
}

function openTransparencyModal(item) {
  const modal = document.getElementById('transparencyModal');
  const title = document.getElementById('modalTitle');
  const subtitle = document.getElementById('modalSubtitle');
  const badgeRow = document.getElementById('modalBadgeRow');
  const body = document.getElementById('modalBody');
  const officialLink = document.getElementById('modalOfficialLinkBtn');

  title.textContent = item.scholarship_name;
  subtitle.textContent = `${item.university} • ${item.country}`;

  // Badges
  let statusClass = 'chip-potential';
  let statusIcon = '⚠️';
  if (item.eligibility_status === 'Eligible') {
    statusClass = 'chip-eligible';
    statusIcon = '✅';
  } else if (item.eligibility_status === 'Not Eligible') {
    statusClass = 'chip-ineligible';
    statusIcon = '❌';
  }

  const dataStatusChip = item.scholarship_data_status === 'illustrative'
    ? `<span class="status-chip chip-illustrative">Demo / Illustrative Data</span>`
    : `<span class="status-chip chip-official">Official Verified Source</span>`;

  badgeRow.innerHTML = `
    <span class="status-chip ${statusClass}">${statusIcon} ${item.eligibility_status}</span>
    ${dataStatusChip}
    <span class="status-chip chip-score">Preference Score: ${item.preference_score}/100</span>
  `;

  // Build Criteria Table Rows
  const breakdownRows = Object.entries(item.criteria_breakdown || {}).map(([key, crit]) => {
    const label = {
      field_of_study: 'Field of Study',
      gpa: 'GPA',
    }[key] || key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
    let badgeHtml = '<span class="status-badge-unknown">⚠️ Unknown</span>';
    if (crit.status === 'Match') {
      badgeHtml = '<span class="status-badge-match">✅ Match</span>';
    } else if (crit.status === 'No Match') {
      badgeHtml = '<span class="status-badge-unmet">❌ No Match</span>';
    }

    return `
      <tr>
        <td style="font-weight: 600; color: var(--navy-900);">${escapeHtml(label)}</td>
        <td class="criteria-cell-status">${badgeHtml}</td>
        <td>
          <div style="font-size: 0.85rem; color: var(--navy-800);">${escapeHtml(crit.details)}</div>
          <div style="font-size: 0.75rem; color: #64748b; margin-top: 4px;">
            <span>Your Profile: <strong>${escapeHtml(String(crit.user_value || 'Not provided'))}</strong></span> &bull; 
            <span>Required: <strong>${escapeHtml(String(crit.required_value || 'Not specified'))}</strong></span>
          </div>
        </td>
      </tr>
    `;
  }).join('');

  // Notice box regarding official vs illustrative
  const noticeBox = item.scholarship_data_status === 'illustrative'
    ? `
      <div class="modal-notice-box illustrative">
        <strong>⚠️ Illustrative Demonstration Record:</strong>
        This opportunity was created synthetically to test and demonstrate edge cases in scholarship matching (such as zero-minimum-GPA or partner fellowships). It is NOT an active official scholarship application.
        <p>No official link exists for illustrative records.</p>
      </div>
    `
    : `
      <div class="modal-notice-box official">
        <strong>🛡️ Verified Official Source:</strong>
        This record is sourced directly from official institutional portals.         Information was last verified on <strong>${item.last_verified || 'Not provided'}</strong>. Please verify deadlines and specific intake requirements directly with the institution.
      </div>
    `;

  body.innerHTML = `
    ${noticeBox}

    <div class="transparency-section">
      <h4 class="transparency-section-title">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"/>
          <line x1="12" y1="16" x2="12" y2="12"/>
          <line x1="12" y1="8" x2="12.01" y2="8"/>
        </svg>
        Recommendation Rationale & Explanation
      </h4>
      <p style="font-size: 0.9rem; color: var(--navy-700); line-height: 1.6; background-color: var(--bg-app); padding: 12px 14px; border-radius: var(--radius-md);">
        ${escapeHtml(item.matching_explanation)}
      </p>
    </div>

    <div class="transparency-section">
      <h4 class="transparency-section-title">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
        </svg>
        Detailed Criteria Breakdown
      </h4>
      <table class="criteria-table">
        <thead>
          <tr>
            <th style="width: 25%;">Criterion</th>
            <th style="width: 20%;">Evaluation</th>
            <th style="width: 55%;">Analysis & Verification</th>
          </tr>
        </thead>
        <tbody>
          ${breakdownRows}
        </tbody>
      </table>
    </div>

    <div class="transparency-section" style="font-size: 0.85rem; color: #64748b;">
      <p><strong>Funding Details:</strong> ${escapeHtml(item.funding_type)} &bull; ${escapeHtml(item.stipend_amount || 'Tuition support only')}</p>
      <p><strong>Application Deadline:</strong> ${escapeHtml(item.application_deadline || 'Consult official portal')}</p>
      <p style="margin-top: 6px; font-style: italic;">Transparency Guarantee: No eligibility decision is determined by the LLM. All matches are strictly verified by the deterministic Python matching engine.</p>
    </div>
  `;

  // Official link button
  if (item.scholarship_data_status !== 'illustrative' && item.official_source) {
    officialLink.href = item.official_source;
    officialLink.style.display = 'inline-flex';
  } else {
    officialLink.removeAttribute('href');
    officialLink.style.display = 'none';
  }

  modal.style.display = 'flex';
}

// ==========================================================================
// AI ASSISTANT CHATBOT INTEGRATION
// ==========================================================================
function initChat() {
  const form = document.getElementById('chatForm');
  const input = document.getElementById('chatInput');
  const clearBtn = document.getElementById('clearChatBtn');
  const sideRefreshBtn = document.getElementById('sideInspectorRefreshBtn');
  const toggleInspectorBtn = document.getElementById('toggleInspectorBtn');
  const assistantLayout = document.querySelector('.assistant-layout');
  const toggleInspectorText = document.getElementById('toggleInspectorText');

  // Restore saved side panel collapsed state
  const savedCollapsed = localStorage.getItem('scholarship_inspector_collapsed') === 'true';
  if (savedCollapsed && assistantLayout) {
    assistantLayout.classList.add('inspector-collapsed');
    toggleInspectorBtn?.classList.add('active');
    if (toggleInspectorText) toggleInspectorText.textContent = 'Show Details';
  }

  // Toggle Inspector click handler
  toggleInspectorBtn?.addEventListener('click', () => {
    if (!assistantLayout) return;
    const isNowCollapsed = assistantLayout.classList.toggle('inspector-collapsed');
    toggleInspectorBtn.classList.toggle('active', isNowCollapsed);
    if (toggleInspectorText) {
      toggleInspectorText.textContent = isNowCollapsed ? 'Show Details' : 'Hide Details';
    }
    localStorage.setItem('scholarship_inspector_collapsed', isNowCollapsed ? 'true' : 'false');
    showToast(isNowCollapsed ? 'Side panel collapsed: Full chat width active.' : 'Side panel restored.', 'info');
  });

  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    handleSendChatMessage();
  });

  input?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendChatMessage();
    }
  });

  input?.addEventListener('input', () => {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 120) + 'px';
  });

  clearBtn?.addEventListener('click', () => {
    STATE.chatHistory = [];
    const container = document.getElementById('chatMessages');
    container.innerHTML = `
      <div class="message-bubble assistant">
        <div class="message-avatar">🎓</div>
        <div class="message-body">
          <div class="message-content">
            <p>New session started! I am your <strong>Scholarship Finder Assistant</strong>.</p>
            <p>Ask any question about international scholarships, summer exchanges, or eligibility requirements for your saved profile.</p>
          </div>
          <div class="message-time">Just now</div>
        </div>
      </div>
    `;
    showToast('Started a fresh conversation session.', 'info');
  });

  // Suggested Prompts click handler
  document.querySelectorAll('.prompt-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      const promptText = chip.getAttribute('data-prompt');
      input.value = promptText;
      handleSendChatMessage();
    });
  });

  sideRefreshBtn?.addEventListener('click', () => {
    updateChatProfileContext();
    showToast('Context refreshed from latest profile data.', 'info');
  });
}

function updateChatProfileContext() {
  const banner = document.getElementById('chatProfileBanner');
  const bannerText = document.getElementById('chatProfileBannerText');
  const sideSummary = document.getElementById('sideProfileSummary');

  const profile = STATE.profile || (localStorage.getItem(STORAGE_KEY) ? JSON.parse(localStorage.getItem(STORAGE_KEY)) : null);

  if (!profile || !profile.nationality || !profile.field_of_study) {
    if (banner) banner.style.display = 'flex';
    if (bannerText) bannerText.textContent = 'Please complete your student profile so recommendations can be accurately verified.';
    if (sideSummary) {
      sideSummary.innerHTML = `
        <div class="empty-side-state">
          No saved profile detected. Create one in <strong>My Profile</strong>.
        </div>
      `;
    }
    return;
  }

  if (banner) banner.style.display = 'none';

  if (sideSummary) {
    sideSummary.innerHTML = `
      <div class="summary-row">
        <span class="summary-label">Nationality:</span>
        <span class="summary-value">${escapeHtml(profile.nationality)}</span>
      </div>
      <div class="summary-row">
        <span class="summary-label">Target Degree:</span>
        <span class="summary-value">${escapeHtml(profile.target_degree || 'Master\'s')}</span>
      </div>
      <div class="summary-row">
        <span class="summary-label">Field:</span>
        <span class="summary-value">${escapeHtml(profile.field_of_study || 'Not specified')}</span>
      </div>
      <div class="summary-row">
        <span class="summary-label">GPA:</span>
        <span class="summary-value">${profile.gpa !== null ? `${profile.gpa}/${profile.gpa_scale || 4.0}` : 'Missing'}</span>
      </div>
      <div class="summary-row">
        <span class="summary-label">English Test:</span>
        <span class="summary-value">${profile.has_english_test ? `${profile.english_test_type} (${profile.english_test_score || 'Score missing'})` : 'No test yet'}</span>
          </div>
          <div class="summary-row">
        <span class="summary-label">Work Experience:</span>
        <span class="summary-value">${profile.has_work_experience === null || profile.has_work_experience === undefined ? 'Not provided' : profile.has_work_experience ? 'Yes' : 'No'}</span>
      </div>
      <div class="summary-row">
        <span class="summary-label">Funding Pref:</span>
        <span class="summary-value">${escapeHtml(profile.funding_preference || 'Any')}</span>
      </div>
    `;
  }
}

async function handleSendChatMessage() {
  if (STATE.isSendingMessage) return;

  const input = document.getElementById('chatInput');
  const message = input.value.trim();
  if (!message) return;

  input.value = '';
  input.style.height = 'auto';

  // Append user message bubble
  appendChatMessage('user', message);
  STATE.chatHistory.push({ role: 'user', content: message });

  // Show typing indicator
  const typingIndicatorId = showTypingIndicator();
  STATE.isSendingMessage = true;

  const profile = STATE.profile || (localStorage.getItem(STORAGE_KEY) ? JSON.parse(localStorage.getItem(STORAGE_KEY)) : null);

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: message,
        profile: profile,
        history: STATE.chatHistory.slice(-6)
      })
    });

    removeTypingIndicator(typingIndicatorId);

    if (!res.ok) {
      throw new Error(`Server returned HTTP ${res.status}`);
    }

    const data = await res.json();
    STATE.chatHistory.push({ role: 'assistant', content: data.assistant_message });

    appendChatMessage('assistant', data.assistant_message, data.relevant_scholarships, data.sources);
    updateSideInspectorResults(data.relevant_scholarships);
  } catch (err) {
    removeTypingIndicator(typingIndicatorId);
    appendChatMessage('assistant', `⚠️ **Error communicating with assistant:** ${err.message}. Please verify the backend server is active.`);
  } finally {
    STATE.isSendingMessage = false;
  }
}

function appendChatMessage(role, content, scholarships = [], sources = []) {
  const container = document.getElementById('chatMessages');
  const bubble = document.createElement('div');
  bubble.className = `message-bubble ${role}`;

  const avatar = role === 'user' ? '👤' : '🎓';
  const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  // Render markdown-like formatting safely
  const formattedContent = formatMarkdown(content);

  // Render cards inside message if scholarships are returned
  let cardsHtml = '';
  if (scholarships && scholarships.length > 0) {
    cardsHtml = `
      <div style="margin-top: 14px; display: flex; flex-direction: column; gap: 8px;">
        <span style="font-size: 0.78rem; font-weight: 700; color: #64748b; text-transform: uppercase;">Direct Matching Cards:</span>
        ${scholarships.map(s => {
          let badge = s.eligibility_status === 'Eligible' ? '✅ Eligible' : (s.eligibility_status === 'Not Eligible' ? '❌ Ineligible' : '⚠️ Potentially Eligible');
          return `
            <div class="mini-scholarship-card" onclick="inspectScholarshipById('${s.scholarship_id}')">
              <div class="mini-card-header">
                <span class="mini-card-title">${escapeHtml(s.scholarship_name)}</span>
                <span style="font-size: 0.72rem; font-weight: 700;">${badge}</span>
              </div>
              <div class="mini-card-sub">${escapeHtml(s.university)} &bull; ${escapeHtml(s.country)}</div>
              <div class="mini-card-tags">
                <span class="status-chip chip-score">Score: ${s.preference_score}</span>
                <span class="status-chip ${s.scholarship_data_status === 'illustrative' ? 'chip-illustrative' : 'chip-official'}">${s.scholarship_data_status}</span>
              </div>
            </div>
          `;
        }).join('')}
      </div>
    `;
  }

  // Official sources list
  let sourcesHtml = '';
  if (sources && sources.length > 0) {
    const validSources = sources.filter(s => s.official_url);
    if (validSources.length > 0) {
      sourcesHtml = `
        <div style="margin-top: 10px; padding-top: 8px; border-top: 1px solid rgba(0,0,0,0.06); font-size: 0.78rem;">
          <strong style="color: var(--navy-800);">Official Portals:</strong>
          <ul style="margin-left: 16px; margin-top: 4px;">
            ${validSources.map(s => `
              <li>
                <a href="${s.official_url}" target="_blank" rel="noopener noreferrer" style="color: var(--blue-600); font-weight: 600;">
                  ${escapeHtml(s.scholarship_name)} (Official Website)
                </a>
                <span style="color: #94a3b8; font-size: 0.72rem;">&bull; Verified: ${s.last_verified || 'Not provided'}</span>
              </li>
            `).join('')}
          </ul>
        </div>
      `;
    }
  }

  bubble.innerHTML = `
    <div class="message-avatar">${avatar}</div>
    <div class="message-body">
      <div class="message-content">
        ${formattedContent}
        ${cardsHtml}
        ${sourcesHtml}
      </div>
      <div class="message-time">${now}</div>
    </div>
  `;

  container.appendChild(bubble);
  scrollChatToBottom(true);
}

function scrollChatToBottom(smooth = true) {
  const container = document.getElementById('chatMessages');
  if (!container) return;
  const doScroll = () => {
    container.scrollTo({
      top: container.scrollHeight,
      behavior: smooth ? 'smooth' : 'auto'
    });
  };
  doScroll();
  requestAnimationFrame(doScroll);
  setTimeout(doScroll, 60);
  setTimeout(doScroll, 180);
}

function updateSideInspectorResults(scholarships) {
  const container = document.getElementById('sideResultsList');
  if (!container || !scholarships || scholarships.length === 0) return;

  container.innerHTML = '';
  scholarships.forEach(item => {
    let statusClass = 'chip-potential';
    let statusIcon = '⚠️';
    if (item.eligibility_status === 'Eligible') {
      statusClass = 'chip-eligible';
      statusIcon = '✅';
    } else if (item.eligibility_status === 'Not Eligible') {
      statusClass = 'chip-ineligible';
      statusIcon = '❌';
    }

    const card = document.createElement('div');
    card.className = 'mini-scholarship-card';
    card.innerHTML = `
      <div class="mini-card-header">
        <span class="mini-card-title">${escapeHtml(item.scholarship_name)}</span>
      </div>
      <div class="mini-card-sub">${escapeHtml(item.university)} (${escapeHtml(item.country)})</div>
      <div class="mini-card-tags">
        <span class="status-chip ${statusClass}">${statusIcon} ${item.eligibility_status}</span>
        <span class="status-chip chip-score">Score: ${item.preference_score}</span>
      </div>
    `;

    card.addEventListener('click', () => {
      openTransparencyModal(item);
    });

    container.appendChild(card);
  });
}

// Global inspect helper called from chat inline cards
window.inspectScholarshipById = function(scholarshipId) {
  const target = STATE.latestMatchingResults.find(s => s.scholarship_id === scholarshipId);
  if (target) {
    openTransparencyModal(target);
  } else {
    // If not in state, fetch single evaluation
    fetch('/api/match', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ profile: STATE.profile || getFormData() })
    })
    .then(r => r.json())
    .then(data => {
      STATE.latestMatchingResults = data.results;
      const found = data.results.find(s => s.scholarship_id === scholarshipId);
      if (found) openTransparencyModal(found);
    });
  }
};

function showTypingIndicator() {
  const container = document.getElementById('chatMessages');
  const id = `typing-${Date.now()}`;
  const indicator = document.createElement('div');
  indicator.id = id;
  indicator.className = 'message-bubble assistant';
  indicator.innerHTML = `
    <div class="message-avatar">🎓</div>
    <div class="message-body">
      <div class="typing-indicator" aria-label="Assistant is analyzing eligibility">
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
      </div>
    </div>
  `;
  container.appendChild(indicator);
  scrollChatToBottom(true);
  return id;
}

function removeTypingIndicator(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

// ==========================================================================
// UTILITY FUNCTIONS
// ==========================================================================
function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function formatMarkdown(text) {
  if (!text) return '';

  let raw = escapeHtml(text);

  // Alert blocks: > [!NOTE] or > [!WARNING]
  raw = raw.replace(/&gt; \[!NOTE\]\s*\n&gt; (.*?)(?=\n\n|$)/gs, '<div class="modal-notice-box official" style="margin-bottom: 10px;"><strong>ℹ️ Note:</strong> $1</div>');
  raw = raw.replace(/&gt; \[!WARNING\]\s*\n&gt; (.*?)(?=\n\n|$)/gs, '<div class="modal-notice-box illustrative" style="margin-bottom: 10px;"><strong>⚠️ Notice:</strong> $1</div>');

  // Headings
  raw = raw.replace(/^### (.*$)/gim, '<h4>$1</h4>');
  raw = raw.replace(/^## (.*$)/gim, '<h3>$1</h3>');
  raw = raw.replace(/^# (.*$)/gim, '<h2>$1</h2>');

  // Bold & Italic
  raw = raw.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  raw = raw.replace(/\*(.*?)\*/g, '<em>$1</em>');

  // Code snippets
  raw = raw.replace(/`([^`]+)`/g, '<code style="background: rgba(0,0,0,0.06); padding: 2px 4px; border-radius: 4px; font-family: var(--font-mono); font-size: 0.85em;">$1</code>');

  // Markdown tables
  raw = raw.replace(/((?:\|[^\n]+\|\r?\n)+)/g, (match) => {
    const lines = match.trim().split(/\r?\n/).filter(l => l.includes('|'));
    if (lines.length < 2) return match;
    const isDivider = /^\|(\s*:?-+:?\s*\|)+$/.test(lines[1].trim());
    const headerLine = lines[0];
    const dataLines = isDivider ? lines.slice(2) : lines.slice(1);

    const parseRow = (line, tag) => {
      const cells = line.split('|').slice(1, -1);
      return `<tr>${cells.map(c => `<${tag} style="padding: 6px 10px; border: 1px solid var(--border-light); font-size: 0.82rem;">${c.trim()}</${tag}>`).join('')}</tr>`;
    };

    const headerHtml = `<thead>${parseRow(headerLine, 'th')}</thead>`;
    const bodyHtml = `<tbody>${dataLines.map(l => parseRow(l, 'td')).join('')}</tbody>`;

    return `<div style="overflow-x: auto; margin: 12px 0;"><table class="criteria-table" style="width: 100%; border-collapse: collapse; background: #ffffff;">${headerHtml}${bodyHtml}</table></div>`;
  });

  // Lists
  raw = raw.replace(/^\- (.*$)/gim, '<li>$1</li>');
  raw = raw.replace(/(<li>.*<\/li>)/gms, '<ul style="margin-left: 20px; margin-bottom: 10px;">$1</ul>');

  // Paragraphs
  const paras = raw.split(/\n\n+/);
  return paras.map(p => {
    if (p.startsWith('<ul') || p.startsWith('<h') || p.startsWith('<div')) return p;
    return `<p>${p.replace(/\n/g, '<br>')}</p>`;
  }).join('');
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast ${type}`;

  const icon = type === 'success' ? '✓' : (type === 'error' ? '✕' : 'ℹ');
  toast.innerHTML = `<span>${icon}</span><span>${escapeHtml(message)}</span>`;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    toast.style.transition = 'all 0.25s ease';
    setTimeout(() => toast.remove(), 250);
  }, 4000);
}
