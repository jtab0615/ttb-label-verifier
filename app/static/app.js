const reviewForm = document.querySelector("[data-review-form]");
const progress = document.querySelector("[data-progress]");
const progressTitle = document.querySelector("[data-progress-title]");
const progressDetail = document.querySelector("[data-progress-detail]");
const uploadInput = document.querySelector("[data-upload-input]");
const uploadStatus = document.querySelector("[data-upload-status]");
const prefersReducedMotion =
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
const SUPPORTED_UPLOAD_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
  "application/pdf",
]);
const SUPPORTED_UPLOAD_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp", ".pdf"];

function setProgressCopy(title, detail) {
  if (progressTitle) {
    progressTitle.textContent = title;
  }
  if (progressDetail) {
    progressDetail.textContent = detail;
  }
}

function formatUploadSize(bytes) {
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function setUploadStatus(state, message) {
  if (!uploadStatus) {
    return;
  }
  uploadStatus.dataset.state = state;
  uploadStatus.textContent = message;
}

function selectedFileHasSupportedType(file) {
  const normalizedName = file.name.toLowerCase();
  if (SUPPORTED_UPLOAD_TYPES.has(file.type)) {
    return true;
  }
  return SUPPORTED_UPLOAD_EXTENSIONS.some((extension) => normalizedName.endsWith(extension));
}

function validateSelectedFile() {
  if (!uploadInput) {
    return true;
  }

  const selectedFile = uploadInput.files && uploadInput.files[0];
  uploadInput.setCustomValidity("");
  uploadInput.removeAttribute("aria-invalid");

  if (!selectedFile) {
    setUploadStatus(
      "idle",
      "No file selected yet. The review starts only after a supported file is chosen.",
    );
    return false;
  }

  if (!selectedFileHasSupportedType(selectedFile)) {
    const message = "Choose a PNG, JPEG, WebP, or PDF label file.";
    uploadInput.setCustomValidity(message);
    uploadInput.setAttribute("aria-invalid", "true");
    setUploadStatus("error", `${message} "${selectedFile.name}" is not a supported file.`);
    return false;
  }

  if (selectedFile.size > MAX_UPLOAD_BYTES) {
    const message = "The selected file is larger than 10 MB. Use a smaller image or PDF.";
    uploadInput.setCustomValidity(message);
    uploadInput.setAttribute("aria-invalid", "true");
    setUploadStatus(
      "error",
      `${message} "${selectedFile.name}" is ${formatUploadSize(selectedFile.size)}.`,
    );
    return false;
  }

  setUploadStatus(
    "ready",
    `Selected "${selectedFile.name}" (${formatUploadSize(selectedFile.size)}). The file will be checked before cloud review starts.`,
  );
  return true;
}

if (uploadInput) {
  uploadInput.addEventListener("change", validateSelectedFile);
}

if (reviewForm && progress) {
  reviewForm.addEventListener("submit", (event) => {
    if (!validateSelectedFile()) {
      event.preventDefault();
      reviewForm.reportValidity();
      progress.hidden = true;
      return;
    }
    if (!reviewForm.reportValidity()) {
      event.preventDefault();
      return;
    }
    const submitButton = reviewForm.querySelector("button[type='submit']");
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = "Reviewing…";
    }
    reviewForm.setAttribute("aria-busy", "true");
    setProgressCopy(
      "Starting the review…",
      "The file is checked first, then the label-reading services compare the supported fields.",
    );
    progress.hidden = false;
    window.setTimeout(() => {
      setProgressCopy(
        "Reading the label…",
        "The review is extracting and comparing the supported fields now.",
      );
    }, 1200);
    window.setTimeout(() => {
      setProgressCopy(
        "Still working…",
        "Cloud timing can vary by a few seconds. Keep this page open. Uncertain or partial evidence will stay in human review.",
      );
    }, 4500);
  });
}

const results = document.querySelector("[data-results]");
if (results) {
  results.focus({ preventScroll: true });
  results.scrollIntoView({
    behavior: prefersReducedMotion ? "auto" : "smooth",
    block: "start",
  });
}

const errorAlert = document.querySelector("[data-error-alert]");
if (errorAlert) {
  errorAlert.focus();
}
