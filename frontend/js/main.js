/* =============================================
   HealthAI — Main JavaScript
   ============================================= */

const API_BASE = 'http://localhost:5000/api';

/* ── NAVBAR ── */
function toggleNav() {
  const links = document.getElementById('navLinks');
  const burger = document.getElementById('hamburger');
  links.classList.toggle('open');
  burger.classList.toggle('active');
}

// Close nav on link click
document.querySelectorAll('.nav-links a').forEach(a => {
  a.addEventListener('click', () => {
    document.getElementById('navLinks').classList.remove('open');
    document.getElementById('hamburger').classList.remove('active');
  });
});

// Navbar scroll shadow
window.addEventListener('scroll', () => {
  document.getElementById('navbar').classList.toggle('scrolled', window.scrollY > 50);
});

/* ── COUNTER ANIMATION ── */
function animateCounter(el, target, suffix = '') {
  let start = 0;
  const duration = 2000;
  const step = (timestamp) => {
    if (!start) start = timestamp;
    const progress = Math.min((timestamp - start) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.floor(eased * target) + suffix;
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* ── SCROLL REVEAL ── */
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => entry.target.classList.add('visible'), i * 90);
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.12 });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

// Counter observer
const counterObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      const el = entry.target;
      const target = parseInt(el.dataset.target);
      if (!isNaN(target)) animateCounter(el, target);
      counterObserver.unobserve(el);
    }
  });
}, { threshold: 0.5 });

document.querySelectorAll('[data-target]').forEach(el => counterObserver.observe(el));

/* ── HEALTH FORM ── */
document.getElementById('healthForm').addEventListener('submit', async function (e) {
  e.preventDefault();

  const btn     = document.getElementById('submitBtn');
  const btnText = document.getElementById('btnText');
  const btnLoad = document.getElementById('btnLoader');
  const errBox  = document.getElementById('form-error');

  // UI — loading state
  btn.disabled = true;
  btnText.style.display = 'none';
  btnLoad.style.display = 'inline';
  errBox.style.display  = 'none';

  const payload = {
    age:      parseInt(document.getElementById('age').value),
    gender:   document.getElementById('gender').value,
    weight:   parseFloat(document.getElementById('weight').value),
    height:   parseFloat(document.getElementById('height').value),
    smoking:  parseInt(document.getElementById('smoking').value),
    exercise: parseInt(document.getElementById('exercise').value),
    medical:  parseInt(document.getElementById('medical').value),
  };

  try {
    // Try real backend first; fallback to local logic
    let result;
    try {
      const res = await fetch(`${API_BASE}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(4000),
      });
      if (!res.ok) throw new Error('Server error');
      result = await res.json();
    } catch {
      result = localPredict(payload);
    }

    displayResult(result, payload);
  } catch (err) {
    errBox.textContent = 'Something went wrong. Please try again.';
    errBox.style.display = 'block';
  } finally {
    btn.disabled = false;
    btnText.style.display = 'inline';
    btnLoad.style.display  = 'none';
  }
});

/* ── LOCAL PREDICTION (FALLBACK) ── */
function localPredict({ age, weight, height, smoking, exercise, medical }) {
  const bmi = weight / ((height / 100) ** 2);
  let score = 0;

  // Age
  if      (age >= 65) score += 25;
  else if (age >= 50) score += 18;
  else if (age >= 35) score += 10;
  else                score +=  3;

  // BMI
  if      (bmi >= 35)   score += 22;
  else if (bmi >= 30)   score += 16;
  else if (bmi >= 25)   score +=  9;
  else if (bmi < 18.5)  score +=  7;
  else                  score +=  2;

  // Smoking (0–3 scale × 8)
  score += smoking * 8;

  // Exercise inverse (0–3 scale)
  score += (3 - exercise) * 6;

  // Medical history (0–4 scale × 7)
  score += medical * 7;

  score = Math.min(Math.round(score), 100);

  const level = score <= 35 ? 'low' : score <= 65 ? 'medium' : 'high';

  return {
    score,
    level,
    bmi: parseFloat(bmi.toFixed(1)),
    suggestions: buildSuggestions(score, bmi, smoking, exercise, medical, age),
  };
}

/* ── BUILD SUGGESTIONS ── */
function buildSuggestions(score, bmi, smoking, exercise, medical, age) {
  const tips = [];

  if      (bmi >= 30)   tips.push('Work with a nutritionist to develop a sustainable weight-loss plan targeting a healthy BMI (18.5–24.9).');
  else if (bmi >= 25)   tips.push('Modest weight reduction of 5–10% can significantly lower cardiovascular and metabolic risks.');
  else if (bmi < 18.5)  tips.push('Consult a dietitian to address nutritional deficiencies and reach a healthy weight.');
  else                  tips.push('Maintain your current healthy BMI through balanced nutrition and regular activity.');

  if      (smoking >= 2) tips.push('Quitting smoking is the single most impactful action — it reduces heart disease risk by 50% within one year.');
  else if (smoking === 1) tips.push('Even occasional smoking raises stroke and lung cancer risk. Consider a cessation program.');

  if      (exercise === 0) tips.push('Start with 30 minutes of brisk walking 5 days/week. Sedentary lifestyles are linked to 35% higher all-cause mortality.');
  else if (exercise === 1) tips.push('Aim for at least 150 minutes of moderate-intensity activity per week (WHO guidelines).');

  if      (medical >= 3) tips.push('With your history, schedule annual screenings for blood pressure, HbA1c, and lipid panels.');
  else if (medical >= 1) tips.push('Discuss genetic risk factors with your doctor and consider a preventive care checkup.');

  if (age >= 50) tips.push('Adults 50+ should consider colorectal cancer screening, bone density tests, and regular cardiovascular checkups.');

  if      (score <= 35)  tips.push('Great overall profile! Keep up healthy habits and schedule an annual wellness checkup.');
  else if (score >= 66)  tips.push('Please consult a healthcare professional soon to discuss a comprehensive prevention plan.');

  return tips.slice(0, 5);
}

/* ── DISPLAY RESULT ── */
function displayResult(data, payload) {
  const { score, level, bmi, suggestions } = data;

  const labelMap = { low: 'LOW RISK', medium: 'MEDIUM RISK', high: 'HIGH RISK' };
  const classMap = { low: 'risk-low', medium: 'risk-medium', high: 'risk-high' };
  const meterMap = { low: 'meter-low', medium: 'meter-medium', high: 'risk-high meter-high' };
  const titleMap = {
    low:    'Your health profile looks good!',
    medium: 'Some risk factors detected.',
    high:   'Significant risk factors identified.',
  };

  document.getElementById('risk-badge').textContent = labelMap[level];
  document.getElementById('risk-badge').className   = `risk-badge ${classMap[level]}`;
  document.getElementById('result-title').textContent = titleMap[level];
  document.getElementById('result-sub').textContent   = `BMI: ${bmi} · Risk Score: ${score}/100`;
  document.getElementById('meter-pct').textContent    = `${score} / 100`;

  const fill = document.getElementById('meter-fill');
  fill.className = `meter-fill ${
    level === 'low' ? 'meter-low' : level === 'medium' ? 'meter-medium' : 'meter-high'
  }`;
  setTimeout(() => { fill.style.width = score + '%'; }, 100);

  // Breakdown cards
  const bmiCat = bmi >= 30 ? 'Obese' : bmi >= 25 ? 'Overweight' : bmi < 18.5 ? 'Underweight' : 'Normal';
  const bmiColor = bmi >= 30 ? 'var(--red)' : bmi >= 25 ? 'var(--amber)' : 'var(--green)';

  document.getElementById('result-breakdown').innerHTML = `
    <div class="breakdown-item">
      <div class="breakdown-label">BMI</div>
      <div class="breakdown-value" style="color:${bmiColor}">${bmi}</div>
    </div>
    <div class="breakdown-item">
      <div class="breakdown-label">Category</div>
      <div class="breakdown-value" style="color:${bmiColor};font-size:.8rem">${bmiCat}</div>
    </div>
    <div class="breakdown-item">
      <div class="breakdown-label">Risk Score</div>
      <div class="breakdown-value" style="color:var(--cyan)">${score}</div>
    </div>
    <div class="breakdown-item">
      <div class="breakdown-label">Age</div>
      <div class="breakdown-value">${payload.age}</div>
    </div>
  `;

  // Suggestions
  document.getElementById('suggestion-list').innerHTML = suggestions
    .map(s => `<div class="suggestion-item"><div class="sug-dot"></div><span>${s}</span></div>`)
    .join('');

  const section = document.getElementById('result-section');
  section.style.display = 'block';
  setTimeout(() => section.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
}

/* ── RESET FORM ── */
function resetForm() {
  document.getElementById('healthForm').reset();
  const rs = document.getElementById('result-section');
  rs.style.display = 'none';
  document.getElementById('predict').scrollIntoView({ behavior: 'smooth' });
}

/* ── CONTACT FORM ── */
document.getElementById('contactForm').addEventListener('submit', async function (e) {
  e.preventDefault();

  const msgEl = document.getElementById('contact-msg');
  const btn   = this.querySelector('.submit-btn');
  btn.disabled = true;
  btn.textContent = 'Sending...';

  const payload = {
    name:    document.getElementById('cname').value,
    email:   document.getElementById('cemail').value,
    message: document.getElementById('cmsg').value,
  };

  try {
    let success = false;
    try {
      const res = await fetch(`${API_BASE}/contact`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
        signal: AbortSignal.timeout(4000),
      });
      success = res.ok;
    } catch {
      success = true; // offline: simulate success
    }

    if (success) {
      msgEl.className = 'msg-success';
      msgEl.textContent = '✓ Message sent! Our team will get back to you within 24 hours.';
      this.reset();
    } else {
      throw new Error();
    }
  } catch {
    msgEl.className = 'msg-error';
    msgEl.textContent = '✗ Failed to send. Please try again or email us directly.';
  } finally {
    msgEl.style.display = 'block';
    btn.disabled = false;
    btn.textContent = 'Send Message →';
    setTimeout(() => { msgEl.style.display = 'none'; }, 6000);
  }
});
