(() => {
  'use strict';

  function initialize() {
    const dialog = document.getElementById('site-dialog');
    const content = document.getElementById('dialog-content');
    const menuToggle = document.getElementById('menu-toggle');
    const primaryNav = document.getElementById('primary-nav');
    const draftKey = 'umesh-raut-contact-draft';
    let returnFocus = null;
    let previousOverflow = '';

    const pages = {
      about: `
        <p class="dialog-eyebrow">About Umesh Raut</p>
        <h2 id="dialog-title" tabindex="-1">A disciplined approach to the markets.</h2>
        <p>I am Umesh Raut, a Trade Expert and Market Expert. This space brings together market analysis, practical trading strategies and algorithmic trading insights.</p>
        <p>The aim is to make the process clearer: understand the market, prepare a plan and build consistent trading habits.</p>
        <button class="button button-gold" type="button" data-action="approach">Explore my approach <span aria-hidden="true">→</span></button>`,
      approach: `
        <p class="dialog-eyebrow">My approach · Interactive walkthrough</p>
        <h2 id="dialog-title" tabindex="-1">Prepare. Plan. Review.</h2>
        <p>Explore the three parts of a deliberate trading process.</p>
        <div class="walkthrough-progress" role="group" aria-label="Walkthrough steps">
          <button class="button button-gold" type="button" data-step="0" aria-pressed="true">1. Prepare</button>
          <button class="button button-dark" type="button" data-step="1" aria-pressed="false">2. Plan</button>
          <button class="button button-dark" type="button" data-step="2" aria-pressed="false">3. Review</button>
        </div>
        <div class="walkthrough-step" id="walkthrough-detail" aria-live="polite"></div>`,
      strategies: `
        <p class="dialog-eyebrow">Trading strategies</p>
        <h2 id="dialog-title" tabindex="-1">Turn an idea into a repeatable process.</h2>
        <p>A useful strategy makes the conditions for a decision explicit before a trade begins.</p>
        <div class="dialog-cards">
          <div class="dialog-card"><h3>Define the setup</h3><p>Specify the market, timeframe and conditions that make the setup valid. Write down what would invalidate it.</p></div>
          <div class="dialog-card"><h3>Set the boundaries</h3><p>Document entry, exit and position-sizing rules. Include trading costs and the possibility of slippage.</p></div>
          <div class="dialog-card"><h3>Evaluate consistently</h3><p>Use a journal and a representative sample of trades to compare results with the original rules.</p></div>
        </div>
        <button class="button button-dark" type="button" data-action="insight-strategy">Read the strategy guide <span aria-hidden="true">→</span></button>`,
      algo: `
        <p class="dialog-eyebrow">Algo trading</p>
        <h2 id="dialog-title" tabindex="-1">Clear rules. Careful testing.</h2>
        <p>Algorithmic trading translates a defined set of rules into software. Automation still needs reliable data, realistic evaluation and oversight.</p>
        <div class="dialog-cards">
          <div class="dialog-card"><h3>Write precise rules</h3><p>Define the signals, eligible instruments, trading hours and conditions that stop the system.</p></div>
          <div class="dialog-card"><h3>Check the assumptions</h3><p>Account for fees and slippage. Keep evaluation data separate from the data used to develop the rules.</p></div>
          <div class="dialog-card"><h3>Monitor the system</h3><p>Paper trading, logs, alerts and a manual stop help reveal problems before a system is relied on.</p></div>
        </div>
        <p>Historical results do not establish how a strategy will perform in future markets.</p>`,
      learning: `
        <p class="dialog-eyebrow">Learning &amp; insights</p>
        <h2 id="dialog-title" tabindex="-1">Build understanding one step at a time.</h2>
        <div class="dialog-cards">
          <div class="dialog-card"><h3>Read the context</h3><p>Learn how trend, volatility and liquidity affect the way price moves.</p></div>
          <div class="dialog-card"><h3>Practice a framework</h3><p>Use a watchlist and a written plan to record observations, scenarios and the evidence behind them.</p></div>
          <div class="dialog-card"><h3>Keep a journal</h3><p>Review decisions alongside outcomes. Separate whether a process was followed from whether a single trade was profitable.</p></div>
        </div>
        <button class="button button-gold" type="button" data-action="all-insights">Browse insights <span aria-hidden="true">→</span></button>`,
      'all-insights': `
        <p class="dialog-eyebrow">Market insights</p>
        <h2 id="dialog-title" tabindex="-1">Ideas for a more deliberate process.</h2>
        <div class="dialog-cards">
          <div class="dialog-card"><p class="dialog-eyebrow">Market Analysis · 15 Dec 2026</p><h3>Nifty Outlook: Key Levels to Watch This Week</h3><p>A framework for identifying relevant areas on a chart and preparing different market scenarios.</p><button class="button button-dark" type="button" data-action="insight-market">Read insight <span aria-hidden="true">→</span></button></div>
          <div class="dialog-card"><p class="dialog-eyebrow">Trading Strategy · 13 Dec 2026</p><h3>How to Build an Effective Trading Strategy</h3><p>Move from a trading idea to documented rules, realistic testing and a useful review process.</p><button class="button button-dark" type="button" data-action="insight-strategy">Read insight <span aria-hidden="true">→</span></button></div>
        </div>`,
      'insight-market': `
        <p class="dialog-eyebrow">Market Analysis · 15 Dec 2026</p>
        <h2 id="dialog-title" tabindex="-1">Nifty Outlook: Key Levels to Watch This Week</h2>
        <p>This preview explains how to build a watchlist of chart levels. It does not include a live Nifty quote or verified price levels.</p>
        <h3>Start with the wider chart</h3>
        <p>Identify recent swing highs and lows, the previous session's range and areas where price has repeatedly reacted. Note the timeframe behind each observation.</p>
        <h3>Prepare more than one scenario</h3>
        <p>Describe what a sustained move above a watched area, a rejection or a range-bound session would look like. Define what evidence would invalidate each scenario.</p>
        <h3>Review after the session</h3>
        <p>Compare the actual price action with your notes. Record what changed and whether your process remained consistent.</p>
        <button class="button button-dark" type="button" data-action="all-insights">Back to insights</button>`,
      'insight-strategy': `
        <p class="dialog-eyebrow">Trading Strategy · 13 Dec 2026</p>
        <h2 id="dialog-title" tabindex="-1">How to Build an Effective Trading Strategy</h2>
        <h3>1. Make the idea testable</h3>
        <p>Choose a market and timeframe, then express the setup using observable conditions. A second person should be able to follow the same rules.</p>
        <h3>2. Define the full trade</h3>
        <p>Document entry, invalidation, exit and position-sizing rules. Include circumstances in which no trade should be taken.</p>
        <h3>3. Test realistic assumptions</h3>
        <p>Consider fees, slippage and different market conditions. Evaluate on data that was not used to fine-tune the strategy, then observe it through paper trading.</p>
        <h3>4. Review the process</h3>
        <p>Track rule adherence, drawdowns and the distribution of outcomes. Changes should address a documented issue rather than a single disappointing result.</p>
        <button class="button button-dark" type="button" data-action="all-insights">Back to insights</button>`,
      contact: `
        <p class="dialog-eyebrow">Get in touch</p>
        <h2 id="dialog-title" tabindex="-1">Start a conversation.</h2>
        <p>Prepare a contact draft for Umesh Raut. This local preview saves it only in your browser; no message is sent.</p>
        <form id="contact-draft-form">
          <label class="field" for="contact-name">Your name<input id="contact-name" name="name" autocomplete="name" maxlength="100" placeholder="Your name"></label>
          <label class="field" for="contact-email">Email (optional)<input id="contact-email" name="email" type="email" autocomplete="email" maxlength="180" placeholder="you@example.com"></label>
          <label class="field" for="contact-message">Message<textarea id="contact-message" name="message" rows="4" maxlength="3000" required placeholder="What would you like to discuss?"></textarea></label>
          <button class="button button-gold" type="submit">Save draft</button>
          <button class="button button-dark" type="button" data-clear-draft>Clear draft</button>
          <p class="form-status" id="contact-status" role="status" aria-live="polite"></p>
        </form>`,
      'member-access': `
        <p class="dialog-eyebrow">Member access</p>
        <h2 id="dialog-title" tabindex="-1">Your next chapter is coming soon.</h2>
        <p>Member sign-in, registration and password recovery are not available yet. You can explore the public insights and learning guides now.</p>
        <button class="button button-gold" type="button" data-action="all-insights">Explore insights <span aria-hidden="true">&rarr;</span></button>`
    };

    const walkthrough = [
      '<h3>1. Prepare the context</h3><p>Review the wider trend, recent price action and upcoming events. Write down observations before deciding what they mean for a possible trade.</p>',
      '<h3>2. Make a clear plan</h3><p>Define the conditions for a setup, what invalidates it and how risk will be managed. Include a scenario in which the best decision is to wait.</p>',
      '<h3>3. Review your decisions</h3><p>Record what happened and whether you followed the plan. Look for recurring patterns across a sample of decisions before changing your process.</p>'
    ];

    function closeMenu() {
      primaryNav?.classList.remove('is-open');
      menuToggle?.setAttribute('aria-expanded', 'false');
    }

    menuToggle?.addEventListener('click', () => {
      const expanded = primaryNav?.classList.toggle('is-open') ?? false;
      menuToggle.setAttribute('aria-expanded', String(expanded));
    });

    function setWalkthroughStep(index) {
      const detail = document.getElementById('walkthrough-detail');
      if (!detail || !Number.isInteger(index) || !walkthrough[index]) return;
      detail.innerHTML = walkthrough[index];
      content.querySelectorAll('[data-step]').forEach((button) => {
        const selected = Number(button.dataset.step) === index;
        button.setAttribute('aria-pressed', String(selected));
        button.classList.toggle('button-gold', selected);
        button.classList.toggle('button-dark', !selected);
      });
    }

    function restoreDraft() {
      try {
        const saved = JSON.parse(localStorage.getItem(draftKey) || 'null');
        if (!saved || typeof saved !== 'object') return;
        const form = document.getElementById('contact-draft-form');
        for (const name of ['name', 'email', 'message']) {
          if (typeof saved[name] === 'string') {
            const field = form.elements.namedItem(name);
            field.value = saved[name].slice(0, field.maxLength);
          }
        }
        document.getElementById('contact-status').textContent = 'Your saved draft has been restored. No message has been sent.';
      } catch {
        // A blocked storage API or malformed saved draft must not prevent contact editing.
      }
    }

    function openPage(action, opener) {
      if (!dialog || !content || !Object.hasOwn(pages, action)) return;
      const wasOpen = dialog.open;
      if (!wasOpen) {
        returnFocus = opener;
        previousOverflow = document.body.style.overflow;
      }
      content.innerHTML = pages[action];
      if (action === 'approach') setWalkthroughStep(0);
      if (action === 'contact') restoreDraft();
      if (!wasOpen) {
        dialog.showModal();
        document.body.style.overflow = 'hidden';
      }
      dialog.scrollTop = 0;
      content.querySelector('#dialog-title')?.focus({ preventScroll: true });
    }

    document.addEventListener('click', (event) => {
      if (!(event.target instanceof Element)) return;
      const actionControl = event.target.closest('[data-action]');
      if (actionControl && Object.hasOwn(pages, actionControl.dataset.action)) {
        event.preventDefault();
        closeMenu();
        openPage(actionControl.dataset.action, actionControl);
        return;
      }
      if (event.target.closest('[data-close-dialog]')) dialog?.close();
      const stepControl = event.target.closest('[data-step]');
      if (stepControl && content?.contains(stepControl)) setWalkthroughStep(Number(stepControl.dataset.step));
      if (event.target.closest('#primary-nav a[href^="#"]')) closeMenu();
      if (event.target.closest('[data-clear-draft]')) {
        const form = document.getElementById('contact-draft-form');
        if (!form) return;
        form.reset();
        const status = document.getElementById('contact-status');
        try {
          localStorage.removeItem(draftKey);
          status.textContent = 'Draft cleared from this browser. No message has been sent.';
        } catch {
          status.textContent = 'The form is cleared, but browser storage could not be accessed to remove any saved draft. No message has been sent.';
        }
      }
    });

    document.addEventListener('submit', (event) => {
      const form = event.target;
      if (!(form instanceof HTMLFormElement) || form.id !== 'contact-draft-form') return;
      event.preventDefault();
      const status = document.getElementById('contact-status');
      const draft = Object.fromEntries(new FormData(form).entries());
      try {
        localStorage.setItem(draftKey, JSON.stringify(draft));
        status.textContent = 'Draft saved in this browser. No message has been sent.';
      } catch {
        status.textContent = 'This browser could not save the draft. Your text remains in the form. No message has been sent.';
      }
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && !dialog?.open && primaryNav?.classList.contains('is-open')) {
        closeMenu();
        menuToggle?.focus();
      }
    });

    if (dialog) {
      let pointerStartedOutside = false;
      const isOutsideDialog = (event) => {
        const bounds = dialog.getBoundingClientRect();
        return event.clientX < bounds.left || event.clientX > bounds.right || event.clientY < bounds.top || event.clientY > bounds.bottom;
      };
      dialog.addEventListener('pointerdown', (event) => {
        pointerStartedOutside = event.target === dialog && isOutsideDialog(event);
      });
      dialog.addEventListener('click', (event) => {
        if (event.target === dialog && pointerStartedOutside && isOutsideDialog(event)) dialog.close();
        pointerStartedOutside = false;
      });
      dialog.addEventListener('close', () => {
        document.body.style.overflow = previousOverflow;
        if (returnFocus?.isConnected && returnFocus.getClientRects().length > 0) {
          returnFocus.focus({ preventScroll: true });
        } else if (menuToggle?.getClientRects().length) {
          menuToggle.focus({ preventScroll: true });
        }
        returnFocus = null;
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initialize, { once: true });
  } else {
    initialize();
  }
})();
