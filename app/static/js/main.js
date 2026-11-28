/**
 * AllerGuard Interactive Frontend Services
 * Handles mobile toggle, asynchronous OCR dropzone uploads, and toast dismissals.
 */

document.addEventListener('DOMContentLoaded', () => {
  // 1. Mobile Navigation Toggle
  const mobileToggle = document.getElementById('mobileToggle');
  const mobileMenu = document.getElementById('mobileMenu');
  if (mobileToggle && mobileMenu) {
    mobileToggle.addEventListener('click', () => {
      mobileMenu.classList.toggle('open');
      const expanded = mobileMenu.classList.contains('open');
      mobileToggle.setAttribute('aria-expanded', expanded);
    });
  }

  // 2. Alert Dismissal
  const alerts = document.querySelectorAll('.alert-dismissible');
  alerts.forEach(alert => {
    const closeBtn = alert.querySelector('.alert-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        alert.style.opacity = '0';
        setTimeout(() => alert.remove(), 200);
      });
    }
  });

  // 2b. Auto-dismiss success alerts after 5 seconds
  document.querySelectorAll('.alert-success').forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.3s ease';
      alert.style.opacity = '0';
      setTimeout(() => alert.remove(), 300);
    }, 5000);
  });

  // 2c. Form Submit Loading Guard — prevents double-submission
  document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', () => {
      const submitBtn = form.querySelector('[type="submit"]');
      if (submitBtn && !submitBtn.classList.contains('btn-loading')) {
        submitBtn.classList.add('btn-loading');
        submitBtn.setAttribute('disabled', 'disabled');
      }
    });
  });

  // 2d. Scroll to screening results if present
  const resultsCard = document.getElementById('screeningResults');
  if (resultsCard) {
    setTimeout(() => {
      resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 150);
  }

  // 3. Image OCR Dropzone Handling
  const dropzone = document.getElementById('ocrDropzone');
  const fileInput = document.getElementById('label_image');
  const textArea = document.getElementById('ingredient_text') || document.getElementById('active_ingredients');
  const ocrStatus = document.getElementById('ocrStatusMessage');
  const ocrSpinner = document.getElementById('ocrSpinner');

  if (dropzone && fileInput) {
    // Click dropzone to open file picker
    dropzone.addEventListener('click', () => fileInput.click());

    // Drag-and-drop visual indicators
    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
      });
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
      });
    });

    // Handle dropped file
    dropzone.addEventListener('drop', (e) => {
      if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
        fileInput.files = e.dataTransfer.files;
        handleFileSelection(fileInput.files[0]);
      }
    });

    // Handle standard file selection
    fileInput.addEventListener('change', () => {
      if (fileInput.files && fileInput.files.length > 0) {
        handleFileSelection(fileInput.files[0]);
      }
    });
  }

  function handleFileSelection(file) {
    if (!file) return;

    // Show filename in dropzone
    const dropzoneText = document.getElementById('dropzoneFileName');
    if (dropzoneText) {
      dropzoneText.textContent = `Selected: ${file.name} (${Math.round(file.size / 1024)} KB)`;
    }

    // Trigger instant client-side OCR extraction via API
    triggerOCR(file);
  }

  function triggerOCR(file) {
    if (!ocrStatus || !ocrSpinner) return;

    const formData = new FormData();
    formData.append('image', file);

    // Grab CSRF token if present
    const csrfToken = document.querySelector('input[name="csrf_token"]');
    if (csrfToken) {
      formData.append('csrf_token', csrfToken.value);
    }

    ocrStatus.textContent = "Scanning label with OCR engine...";
    ocrStatus.style.display = 'block';
    ocrSpinner.style.display = 'inline-block';

    fetch('/screen/api/ocr', {
      method: 'POST',
      body: formData
    })
    .then(res => res.json())
    .then(data => {
      ocrSpinner.style.display = 'none';
      if (data.success && data.text) {
        ocrStatus.className = 'form-hint text-success';
        ocrStatus.textContent = `✓ Text extracted (${data.confidence || 0}% confidence). You can review or edit below.`;
        if (textArea) {
          textArea.value = data.text;
        }
      } else {
        ocrStatus.className = 'form-hint text-warning';
        ocrStatus.textContent = data.message || "OCR could not read the text clearly. Please paste ingredients manually.";
      }
    })
    .catch(err => {
      ocrSpinner.style.display = 'none';
      ocrStatus.className = 'form-hint text-muted';
      ocrStatus.textContent = "File selected. Text will be extracted upon submitting the form.";
    });
  }
});
