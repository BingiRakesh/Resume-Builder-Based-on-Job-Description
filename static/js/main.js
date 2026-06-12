document.addEventListener('DOMContentLoaded', () => {
    // Elements
    const dropZone = document.getElementById('dropZone');
    const resumeFileInput = document.getElementById('resumeFile');
    const fileInfo = document.getElementById('fileInfo');
    const selectedFileName = document.getElementById('selectedFileName');
    const btnRemoveFile = document.getElementById('btnRemoveFile');
    const uploadError = document.getElementById('uploadError');
    const analyzeForm = document.getElementById('analyzeForm');
    const jobDescriptionInput = document.getElementById('jobDescription');
    const btnSubmit = document.getElementById('btnSubmit');

    // Sections
    const inputSection = document.getElementById('inputSection');
    const progressSection = document.getElementById('progressSection');
    const resultsSection = document.getElementById('resultsSection');
    const loaderFill = document.getElementById('loaderFill');
    const configPanel = document.getElementById('configPanel');
    const workspace = document.querySelector('.workspace');

    // Dashboard Elements
    const scoreVal = document.getElementById('scoreVal');
    const scoreGaugeFill = document.getElementById('scoreGaugeFill');
    const scoreRating = document.getElementById('scoreRating');
    const skillsScoreBar = document.getElementById('skillsScoreBar');
    const skillsScoreVal = document.getElementById('skillsScoreVal');
    const expScoreBar = document.getElementById('expScoreBar');
    const expScoreVal = document.getElementById('expScoreVal');
    const keywordScoreBar = document.getElementById('keywordScoreBar');
    const keywordScoreVal = document.getElementById('keywordScoreVal');
    const justificationText = document.getElementById('justificationText');
    const missingKeywordsContainer = document.getElementById('missingKeywordsContainer');
    const missingHardSkills = document.getElementById('missingHardSkills');
    const missingSoftSkills = document.getElementById('missingSoftSkills');
    const recommendationsList = document.getElementById('recommendationsList');
    const optimizedResumeContent = document.getElementById('optimizedResumeContent');

    // Action Buttons
    const btnRestart = document.getElementById('btnRestart');
    const btnCopyMarkdown = document.getElementById('btnCopyMarkdown');

    let selectedFile = null;
    let finalOptimizedResumeMarkdown = '';
    let feedbackSummaryText = '';

    // --- Drag & Drop Handlers ---
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.add('dragover');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
            dropZone.classList.remove('dragover');
        }, false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    resumeFileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    async function handleFileSelection(file) {
        const ext = file.name.split('.').pop().toLowerCase();
        if (ext !== 'pdf' && ext !== 'docx') {
            alert('Unsupported file type. Please upload a PDF or DOCX file.');
            return;
        }
        
        // Hide previous errors
        uploadError.classList.add('hidden');
        
        // Show validation state in UI
        selectedFileName.textContent = 'Validating file content...';
        dropZone.classList.add('hidden');
        fileInfo.classList.remove('hidden');
        
        const formData = new FormData();
        formData.append('resume', file);
        
        try {
            const response = await fetch('/api/validate-resume', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                throw new Error('Server validation check failed.');
            }
            
            const data = await response.json();
            if (!data.valid) {
                throw new Error(data.error || 'The uploaded file is empty or unreadable.');
            }
            
            // Success: set the selected file and update label
            selectedFile = file;
            selectedFileName.textContent = file.name;
            resumeFileInput.required = false; // Bypass native HTML validation
        } catch (error) {
            console.error('Validation failed:', error);
            
            // Show error message inline below file drop zone
            uploadError.textContent = error.message;
            uploadError.classList.remove('hidden');
            
            // Reset files selection on failure
            selectedFile = null;
            selectedFileName.textContent = '';
            fileInfo.classList.add('hidden');
            dropZone.classList.remove('hidden');
            resumeFileInput.value = '';
            resumeFileInput.required = true;
        }
    }

    btnRemoveFile.addEventListener('click', () => {
        selectedFile = null;
        selectedFileName.textContent = '';
        fileInfo.classList.add('hidden');
        dropZone.classList.remove('hidden');
        uploadError.classList.add('hidden'); // Clear error
        resumeFileInput.value = '';
        resumeFileInput.required = true;
    });

    // --- Form Submission & Pipeline Connection ---
    analyzeForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const jd = jobDescriptionInput.value.trim();

        if (!selectedFile) {
            alert('Please upload a resume first.');
            return;
        }
        if (!jd) {
            alert('Please paste a job description.');
            jobDescriptionInput.focus();
            return;
        }

        // Prep UI transitions
        inputSection.classList.add('hidden');
        if (configPanel) configPanel.classList.add('hidden');
        if (workspace) workspace.classList.add('full-width');
        progressSection.classList.remove('hidden');
        resetProgressCards();
        updateLoaderBar(0);

        const formData = new FormData();
        formData.append('resume', selectedFile);
        formData.append('jd', jd);

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Failed to initialize agent analysis.');
            }

            const reader = response.body.getReader();
            const decoder = new TextDecoder('utf-8');
            let buffer = '';
            
            // Shared pipeline variables across stream events
            let atsData = null;
            let gapData = null;
            let optData = null;

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n\n');
                buffer = lines.pop(); // Leave incomplete lines in buffer

                for (const line of lines) {
                    if (line.trim().startsWith('data: ')) {
                        const rawJson = line.replace(/^data:\s*/, '').trim();
                        let event;
                        try {
                            event = JSON.parse(rawJson);
                        } catch (jsonErr) {
                            console.error('Error parsing stream step JSON:', jsonErr, rawJson);
                            continue;
                        }
                        
                        // Process event step
                        handlePipelineStep(event);
                        
                        // If there's a pipeline error, throw it so the outer catch can alert the user
                        if (event.step === 'error' || event.status === 'failed') {
                            throw new Error(event.message || 'Pipeline process error.');
                        }

                        // Cache objects when they successfully land
                        if (event.step === 'ats_score' && event.status === 'success') {
                            atsData = event.data;
                        } else if (event.step === 'gap_analysis' && event.status === 'success') {
                            gapData = event.data;
                        } else if (event.step === 'optimize_resume' && event.status === 'success') {
                            optData = event.data;
                        }
                    }
                }
            }

            // Successfully finished streaming
            if (atsData && gapData && optData) {
                // Wait briefly for user to absorb success check
                setTimeout(() => {
                    progressSection.classList.add('hidden');
                    resultsSection.classList.remove('hidden');
                    renderDashboard(atsData, gapData, optData);
                }, 1000);
            } else {
                throw new Error('The matching process completed but failed to create the final report.');
            }

        } catch (error) {
            console.error('Error during execution:', error);
            alert(`Execution Error: ${error.message}`);
            
            // Revert back to input panel so user can try again
            progressSection.classList.add('hidden');
            if (configPanel) configPanel.classList.remove('hidden');
            if (workspace) workspace.classList.remove('full-width');
            inputSection.classList.remove('hidden');
        }
    });

    // --- Progress State Operations ---
    const PIPELINE_STEPS = ['extract', 'parse_resume', 'parse_jd', 'ats_score', 'gap_analysis', 'optimize_resume'];

    function resetProgressCards() {
        PIPELINE_STEPS.forEach(step => {
            const card = document.getElementById(`step-${step}`);
            if (card) {
                card.setAttribute('data-state', 'pending');
                const msgEl = card.querySelector('.step-msg');
                if (msgEl) {
                    if (step === 'extract') msgEl.textContent = 'Extracting text from your file...';
                    if (step === 'parse_resume') msgEl.textContent = 'Understanding your skills & experience...';
                    if (step === 'parse_jd') msgEl.textContent = 'Finding job requirements and duties...';
                    if (step === 'ats_score') msgEl.textContent = 'Checking how well your profile matches the job...';
                    if (step === 'gap_analysis') msgEl.textContent = 'Finding missing skills and recommendations...';
                    if (step === 'optimize_resume') msgEl.textContent = 'Creating your new tailored resume...';
                }
            }
        });
    }

    function handlePipelineStep(event) {
        const { step, status, message } = event;
        const card = document.getElementById(`step-${step}`);
        if (!card) return;

        card.setAttribute('data-state', status);
        const msgEl = card.querySelector('.step-msg');
        if (msgEl && message) {
            msgEl.textContent = message;
        }

        // Calculate progress percentage based on step index
        const stepIndex = PIPELINE_STEPS.indexOf(step);
        if (stepIndex !== -1) {
            let pct = Math.round(((stepIndex + (status === 'success' ? 1 : 0.5)) / PIPELINE_STEPS.length) * 100);
            updateLoaderBar(pct);
        }
    }

    function updateLoaderBar(percent) {
        loaderFill.style.width = `${percent}%`;
    }

    // --- Dashboard Rendering & HTML Output Generators ---
    function renderDashboard(ats, gap, opt) {
        // 1. Render ATS score circle gauge (using SVG stroke-dashoffset)
        const score = ats.overall_score || 0;
        scoreVal.textContent = score;
        
        // Gauge circumference is 2 * pi * radius (40) = 251.2
        const circumference = 251.2;
        const offset = circumference - (circumference * score) / 100;
        scoreGaugeFill.style.strokeDashoffset = offset;

        // Apply score colors and classifications
        scoreRating.className = 'score-rating'; // reset
        if (score >= 80) {
            scoreRating.textContent = 'Excellent Match';
            scoreRating.classList.add('excellent');
            scoreGaugeFill.style.stroke = 'var(--accent-emerald)';
        } else if (score >= 60) {
            scoreRating.textContent = 'Moderate Match';
            scoreRating.classList.add('average');
            scoreGaugeFill.style.stroke = 'var(--accent-amber)';
        } else {
            scoreRating.textContent = 'Poor Match';
            scoreRating.classList.add('weak');
            scoreGaugeFill.style.stroke = 'var(--accent-crimson)';
        }

        // 2. Breakdown bars
        const breakdown = ats.breakdown || {};
        const skillsVal = breakdown.skills_match_score || 0;
        const expVal = breakdown.experience_match_score || 0;
        const kwVal = breakdown.keyword_match_score || 0;

        skillsScoreBar.style.width = `${skillsVal}%`;
        skillsScoreVal.textContent = `${skillsVal}%`;
        expScoreBar.style.width = `${expVal}%`;
        expScoreVal.textContent = `${expVal}%`;
        keywordScoreBar.style.width = `${kwVal}%`;
        keywordScoreVal.textContent = `${kwVal}%`;

        // 3. Justification summary text
        feedbackSummaryText = ats.justification || 'No description provided.';
        justificationText.textContent = feedbackSummaryText;

        // 4. Missing Keywords tags
        missingKeywordsContainer.innerHTML = '';
        const keywords = gap.missing_keywords || [];
        if (keywords.length === 0) {
            missingKeywordsContainer.innerHTML = '<span class="helper-text">None found! Excellent keyword alignment.</span>';
        } else {
            keywords.forEach(kw => {
                const badge = document.createElement('span');
                badge.className = 'tag-badge';
                badge.textContent = kw;
                missingKeywordsContainer.appendChild(badge);
            });
        }

        // 5. Missing Skills checklists
        missingHardSkills.innerHTML = '';
        const hardSkills = gap.missing_skills?.hard_skills || [];
        if (hardSkills.length === 0) {
            missingHardSkills.innerHTML = '<li>None identified</li>';
        } else {
            hardSkills.forEach(skill => {
                const li = document.createElement('li');
                li.textContent = skill;
                missingHardSkills.appendChild(li);
            });
        }

        missingSoftSkills.innerHTML = '';
        const softSkills = gap.missing_skills?.soft_skills || [];
        if (softSkills.length === 0) {
            missingSoftSkills.innerHTML = '<li>None identified</li>';
        } else {
            softSkills.forEach(skill => {
                const li = document.createElement('li');
                li.textContent = skill;
                missingSoftSkills.appendChild(li);
            });
        }

        // 6. Actionable Recommendations list
        recommendationsList.innerHTML = '';
        const recommendations = gap.actionable_recommendations || [];
        if (recommendations.length === 0) {
            recommendationsList.innerHTML = '<li>No changes recommended. Great job!</li>';
        } else {
            recommendations.forEach(rec => {
                const li = document.createElement('li');
                li.textContent = rec;
                recommendationsList.appendChild(li);
            });
        }

        // 7. Optimized Resume render from markdown
        finalOptimizedResumeMarkdown = opt.optimized_markdown || '';
        if (optimizedResumeContent) {
            optimizedResumeContent.innerHTML = parseMarkdown(finalOptimizedResumeMarkdown);
        }
    }

    // --- Action Button Handlers ---
    btnRestart.addEventListener('click', () => {
        resultsSection.classList.add('hidden');
        if (configPanel) configPanel.classList.remove('hidden');
        if (workspace) workspace.classList.remove('full-width');
        inputSection.classList.remove('hidden');
        
        // Clear any validation errors
        uploadError.classList.add('hidden');
        
        // Clear JD text but keep API key and file selection
        jobDescriptionInput.value = '';
    });

    btnCopyMarkdown.addEventListener('click', () => {
        if (!feedbackSummaryText) return;
        navigator.clipboard.writeText(feedbackSummaryText).then(() => {
            const originalText = btnCopyMarkdown.textContent;
            btnCopyMarkdown.textContent = 'Copied!';
            btnCopyMarkdown.style.background = 'var(--accent-emerald)';
            setTimeout(() => {
                btnCopyMarkdown.textContent = originalText;
                btnCopyMarkdown.style.background = '';
            }, 2000);
        }).catch(err => {
            console.error('Failed to copy text:', err);
        });
    });


    // --- Lightweight Markdown Parser ---
    function parseMarkdown(md) {
        if (!md) return '';
        
        const lines = md.split('\n');
        let html = '';
        let inList = false;

        for (let line of lines) {
            let trimmed = line.trim();

            // Headers
            if (trimmed.startsWith('# ')) {
                if (inList) { html += '</ul>'; inList = false; }
                html += `<h1>${trimmed.slice(2)}</h1>`;
                continue;
            }
            if (trimmed.startsWith('## ')) {
                if (inList) { html += '</ul>'; inList = false; }
                html += `<h2>${trimmed.slice(3)}</h2>`;
                continue;
            }
            if (trimmed.startsWith('### ')) {
                if (inList) { html += '</ul>'; inList = false; }
                html += `<h3>${trimmed.slice(4)}</h3>`;
                continue;
            }

            // Bullet Lists
            if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
                if (!inList) {
                    html += '<ul>';
                    inList = true;
                }
                let content = trimmed.slice(2);
                content = parseInlineMarkdown(content);
                html += `<li>${content}</li>`;
                continue;
            }

            // Break the list tag if a non-bullet line occurs
            if (inList && !trimmed.startsWith('- ') && !trimmed.startsWith('* ')) {
                html += '</ul>';
                inList = false;
            }

            // Empty lines
            if (trimmed === '') {
                html += '<br />';
            } else {
                html += `<p>${parseInlineMarkdown(trimmed)}</p>`;
            }
        }

        if (inList) {
            html += '</ul>';
        }

        return html;
    }

    function parseInlineMarkdown(text) {
        // Escape HTML
        let escaped = text
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;');

        // Bold text (**text**)
        escaped = escaped.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Italic text (*text*)
        escaped = escaped.replace(/\*(.*?)\*/g, '<em>$1</em>');
        // Inline code (`code`)
        escaped = escaped.replace(/`(.*?)`/g, '<code>$1</code>');

        return escaped;
    }
});
