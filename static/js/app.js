document.addEventListener("DOMContentLoaded", () => {
    // Theme Management
    const themeToggle = document.getElementById("themeToggle");
    const currentTheme = localStorage.getItem("theme") || "dark";

    document.documentElement.setAttribute("data-theme", currentTheme);
    if (themeToggle) {
        themeToggle.checked = currentTheme === "light";
        themeToggle.addEventListener("change", function () {
            const theme = this.checked ? "light" : "dark";
            document.documentElement.setAttribute("data-theme", theme);
            localStorage.setItem("theme", theme);
        });
    }

    // State Variables
    let selectedStyle = "default";
    let selectedSamples = 1;
    let uploadedFile = null;
    let recordedBlob = null;
    
    // Recording variables
    let mediaRecorder = null;
    let audioChunks = [];
    let audioContext = null;
    let analyser = null;
    let dataArray = null;
    let bufferLength = 0;
    let animationFrameId = null;
    let isRecording = false;

    // DOM Elements
    const styleCards = document.querySelectorAll(".style-card");
    const varBtns = document.querySelectorAll(".var-btn");
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("fileInput");
    const fileInfo = document.getElementById("fileInfo");
    const recordBtn = document.getElementById("recordBtn");
    const recordStatus = document.getElementById("recordStatus");
    const audioPreview = document.getElementById("audioPreview");
    const waveformCanvas = document.getElementById("waveformCanvas");
    const generateBtn = document.getElementById("generateBtn");
    const progressOverlay = document.getElementById("progressOverlay");

    // Style Card Selection
    styleCards.forEach(card => {
        card.addEventListener("click", () => {
            styleCards.forEach(c => c.classList.remove("selected"));
            card.classList.add("selected");
            selectedStyle = card.dataset.style;
        });
    });

    // Variations Selection
    varBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            varBtns.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            selectedSamples = parseInt(btn.dataset.val);
        });
    });

    // Drag & Drop File Upload Handlers
    if (dropzone && fileInput) {
        dropzone.addEventListener("click", () => fileInput.click());

        fileInput.addEventListener("change", (e) => {
            handleFiles(e.target.files);
        });

        dropzone.addEventListener("dragover", (e) => {
            e.preventDefault();
            dropzone.classList.add("dragover");
        });

        ["dragleave", "dragend"].forEach(type => {
            dropzone.addEventListener(type, () => {
                dropzone.classList.remove("dragover");
            });
        });

        dropzone.addEventListener("drop", (e) => {
            e.preventDefault();
            dropzone.classList.remove("dragover");
            handleFiles(e.dataTransfer.files);
        });
    }

    function handleFiles(files) {
        if (files.length > 0) {
            const file = files[0];
            const ext = file.name.split('.').pop().toLowerCase();
            const allowed = ["wav", "mp3", "m4a", "webm", "ogg"];
            
            if (allowed.includes(ext)) {
                uploadedFile = file;
                recordedBlob = null; // Clear microphone recording if uploading a file
                
                // Update file info display
                fileInfo.innerHTML = `
                    <div class="alert alert-success d-inline-block py-1 px-3 mt-2 mb-0">
                        <i class="bi bi-file-earmark-music-fill"></i> ${file.name} (${(file.size / (1024 * 1024)).toFixed(2)} MB)
                    </div>
                `;
                
                // If microphone preview is showing, hide it
                if (audioPreview) {
                    audioPreview.style.display = "none";
                }
                
                checkGenerateState();
            } else {
                alert(`Invalid file extension. Allowed: ${allowed.join(", ")}`);
            }
        }
    }

    // Audio Visualizer Drawing Loop
    function drawWaveform() {
        if (!isRecording) return;

        animationFrameId = requestAnimationFrame(drawWaveform);
        analyser.getByteTimeDomainData(dataArray);

        const canvasCtx = waveformCanvas.getContext("2d");
        const width = waveformCanvas.width;
        const height = waveformCanvas.height;

        canvasCtx.fillStyle = "rgba(10, 11, 22, 0.4)";
        canvasCtx.fillRect(0, 0, width, height);

        canvasCtx.lineWidth = 3;
        // Draw colorful glow line matching our theme gradient
        const gradient = canvasCtx.createLinearGradient(0, 0, width, 0);
        gradient.addColorStop(0, '#00f2fe');
        gradient.addColorStop(1, '#4facfe');
        canvasCtx.strokeStyle = gradient;

        canvasCtx.beginPath();

        const sliceWidth = width * 1.0 / bufferLength;
        let x = 0;

        for (let i = 0; i < bufferLength; i++) {
            const v = dataArray[i] / 128.0;
            const y = v * height / 2;

            if (i === 0) {
                canvasCtx.moveTo(x, y);
            } else {
                canvasCtx.lineTo(x, y);
            }

            x += sliceWidth;
        }

        canvasCtx.lineTo(width, height / 2);
        canvasCtx.stroke();
    }

    // Microphone Recording Logic
    if (recordBtn) {
        recordBtn.addEventListener("click", () => {
            if (isRecording) {
                stopRecording();
            } else {
                startRecording();
            }
        });
    }

    async function startRecording() {
        audioChunks = [];
        uploadedFile = null; // Clear uploaded file if starting mic record
        if (fileInfo) fileInfo.innerHTML = "";

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            // Set up MediaRecorder
            // Use standard webm or wav depending on browser capabilities
            let options = { mimeType: 'audio/webm' };
            if (!MediaRecorder.isTypeSupported('audio/webm')) {
                options = { mimeType: 'audio/ogg' };
            }
            
            mediaRecorder = new MediaRecorder(stream, options);
            mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0) {
                    audioChunks.push(e.data);
                }
            };

            mediaRecorder.onstop = () => {
                const mimeType = mediaRecorder.mimeType;
                recordedBlob = new Blob(audioChunks, { type: mimeType });
                
                // Show playback preview
                const audioURL = URL.createObjectURL(recordedBlob);
                if (audioPreview) {
                    audioPreview.src = audioURL;
                    audioPreview.style.display = "block";
                }
                
                // Terminate audio nodes
                if (stream) {
                    stream.getTracks().forEach(track => track.stop());
                }
                
                checkGenerateState();
            };

            // Audio Visualizer Setup
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const source = audioContext.createMediaStreamSource(stream);
            analyser = audioContext.createAnalyser();
            analyser.fftSize = 2048;
            bufferLength = analyser.frequencyBinCount;
            dataArray = new Uint8Array(bufferLength);
            source.connect(analyser);

            waveformCanvas.style.display = "block";
            isRecording = true;
            recordBtn.classList.add("recording");
            recordBtn.innerHTML = '<i class="bi bi-stop-fill"></i>';
            recordStatus.textContent = "Recording... Click to stop";
            
            // Start visualizer loop
            drawWaveform();
            
            mediaRecorder.start();
        } catch (err) {
            console.error("Microphone access denied: ", err);
            alert("Could not access microphone. Please check browser permissions.");
        }
    }

    function stopRecording() {
        if (mediaRecorder && isRecording) {
            mediaRecorder.stop();
            isRecording = false;
            recordBtn.classList.remove("recording");
            recordBtn.innerHTML = '<i class="bi bi-mic-fill"></i>';
            recordStatus.textContent = "Recording saved. Ready!";
            
            if (animationFrameId) {
                cancelAnimationFrame(animationFrameId);
            }
        }
    }

    function checkGenerateState() {
        if (uploadedFile || recordedBlob) {
            generateBtn.removeAttribute("disabled");
        } else {
            generateBtn.setAttribute("disabled", "true");
        }
    }

    // Submit Logic & step-by-step progress rendering
    if (generateBtn) {
        generateBtn.addEventListener("click", () => {
            const fileToSend = uploadedFile || recordedBlob;
            if (!fileToSend) return;

            const formData = new FormData();
            
            // Name file appropriately so backend knows standard extension
            if (uploadedFile) {
                formData.append("audio", fileToSend, uploadedFile.name);
            } else {
                // recorded WebM/Ogg/Wav
                const extension = recordedBlob.type.includes("ogg") ? "ogg" : "webm";
                formData.append("audio", fileToSend, `mic_recording.${extension}`);
            }

            formData.append("style", selectedStyle);
            formData.append("samples", selectedSamples);

            // Open Progress Overlay
            progressOverlay.classList.add("active");
            resetProgressSteps();

            // Run process updates
            const steps = [
                { id: "stepUpload", duration: 1000, label: "Uploading audio to server..." },
                { id: "stepTranscribe", duration: 3500, label: "Transcribing speech using Whisper..." },
                { id: "stepTranslate", duration: 2000, label: "Detecting language & translating to English..." },
                { id: "stepEnhance", duration: 1500, label: "Enhancing image prompt (Style & Emotion)..." },
                { id: "stepMonster", duration: 12000, label: "Generating image variations on MonsterAPI..." },
                { id: "stepSave", duration: 2000, label: "Downloading and saving final outputs..." }
            ];

            let stepIdx = 0;
            function runNextStepSimulation() {
                if (stepIdx >= steps.length) return;
                
                const step = steps[stepIdx];
                const element = document.getElementById(step.id);
                if (element) {
                    element.classList.remove("completed");
                    element.classList.add("active");
                }

                setTimeout(() => {
                    if (element) {
                        element.classList.remove("active");
                        element.classList.add("completed");
                        // Add checkmark check icon
                        const icon = element.querySelector(".step-icon");
                        if (icon) icon.innerHTML = '<i class="bi bi-check-lg"></i>';
                    }
                    stepIdx++;
                    runNextStepSimulation();
                }, step.duration);
            }

            // Start step simulation visual feedback
            runNextStepSimulation();

            // Submit Ajax
            fetch("/generate", {
                method: "POST",
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => { throw err; });
                }
                return response.json();
            })
            .then(data => {
                if (data.success && data.redirect_url) {
                    // Mark all remaining steps completed instantly before redirecting
                    steps.forEach(s => {
                        const el = document.getElementById(s.id);
                        if (el) {
                            el.classList.remove("active");
                            el.classList.add("completed");
                            const icon = el.querySelector(".step-icon");
                            if (icon) icon.innerHTML = '<i class="bi bi-check-lg"></i>';
                        }
                    });
                    
                    setTimeout(() => {
                        window.location.href = data.redirect_url;
                    }, 500);
                } else {
                    throw new Error(data.error || "Generation process failed.");
                }
            })
            .catch(err => {
                console.error("Submission failed: ", err);
                progressOverlay.classList.remove("active");
                alert("Generation failed: " + (err.error || err.message || err));
            });
        });
    }

    function resetProgressSteps() {
        const stepIds = ["stepUpload", "stepTranscribe", "stepTranslate", "stepEnhance", "stepMonster", "stepSave"];
        stepIds.forEach((id, idx) => {
            const el = document.getElementById(id);
            if (el) {
                el.classList.remove("active", "completed");
                const icon = el.querySelector(".step-icon");
                if (icon) icon.innerHTML = (idx + 1).toString();
            }
        });
    }
});
