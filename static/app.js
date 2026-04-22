const toggle = document.getElementById("themeToggle");
const label = document.getElementById("themeLabel");

const fileInput = document.getElementById("fileInput");
const preview = document.getElementById("preview");
const output = document.getElementById("output");
const statusDiv = document.getElementById("status");
const runBtn = document.getElementById("runOcrBtn");

// ---------- THEME ----------
function setTheme(dark) {
    document.body.classList.toggle("dark", dark);
    label.textContent = dark ? "dark mode" : "light mode";
    localStorage.setItem("theme", dark ? "dark" : "light");
}

toggle.addEventListener("change", () => {
    setTheme(toggle.checked);
});

(function init() {
    const saved = localStorage.getItem("theme");
    const dark = saved === "dark";
    toggle.checked = dark;
    setTheme(dark);
})();

// ---------- PDF PREVIEW ----------
fileInput.addEventListener("change", () => {
    const file = fileInput.files[0];
    if (!file) {
        preview.src = "";
        output.textContent = "Upload a PDF file to begin...";
        statusDiv.textContent = "Ready";
        return;
    }
    
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        alert("Please select a PDF file");
        fileInput.value = "";
        return;
    }
    
    preview.src = URL.createObjectURL(file);
    output.textContent = "PDF loaded. Click 'Run OCR' to extract text...";
    statusDiv.textContent = "PDF loaded, ready for OCR";
});

// ---------- UPLOAD / OCR ----------
async function upload() {
    const file = fileInput.files[0];
    
    if (!file) {
        alert("Please select a PDF file first");
        return;
    }
    
    // Disable button during processing
    if (runBtn) {
        runBtn.disabled = true;
        runBtn.textContent = "Processing...";
    }
    
    statusDiv.textContent = "Processing...";
    output.textContent = "Recognizing text, please wait...";
    
    const fd = new FormData();
    fd.append("file", file);
    
    try {
        const res = await fetch("/upload", {
            method: "POST",
            body: fd
        });
        
        if (!res.ok) {
            throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        }
        
        const data = await res.json();
        
        if (data.text && data.text.trim()) {
            output.textContent = data.text;
            statusDiv.textContent = data.message || `Done (${data.source})`;
        } else {
            output.textContent = data.message || "No text found in the PDF";
            statusDiv.textContent = "No text detected";
        }
        
    } catch (err) {
        console.error("Upload error:", err);
        output.textContent = `Error: ${err.message}. Please check if the server is running.`;
        statusDiv.textContent = "Failed";
        
    } finally {
        // Re-enable button
        if (runBtn) {
            runBtn.disabled = false;
            runBtn.textContent = "Run OCR";
        }
    }
}
