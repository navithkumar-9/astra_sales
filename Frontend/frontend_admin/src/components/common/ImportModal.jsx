/* eslint-disable no-unused-vars, react-hooks/exhaustive-deps */
import { useState, useEffect, useRef } from 'react';
import API from '../../api/axios';
import { useToast } from '../../context/ToastContext';

const ImportModal = ({ isOpen, onClose, entity = 'enquiries', title, onImportSuccess }) => {
    const { showToast } = useToast();

    // Steps: 'ready', 'importing', 'finished'
    const [step, setStep] = useState('ready');
    const [selectedFile, setSelectedFile] = useState(null);
    const [isDragging, setIsDragging] = useState(false);
    const [downloadingTemplate, setDownloadingTemplate] = useState(null); // 'xlsx' | 'csv' | null
    const [uploading, setUploading] = useState(false);

    // Job progress state
    const [jobId, setJobId] = useState(null);
    const [jobStatus, setJobStatus] = useState(null); // 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'PARTIAL' | 'FAILED'
    const [progress, setProgress] = useState(0);
    const [jobData, setJobData] = useState({
        total_rows: 0,
        processed_rows: 0,
        success_count: 0,
        error_count: 0,
        error_log: [],
    });

    const pollTimerRef = useRef(null);
    const fileInputRef = useRef(null);

    // Human-friendly title
    const modalTitle = title || `Import ${entity.charAt(0).toUpperCase() + entity.slice(1)}`;

    // Reset state when modal is opened or closed
    useEffect(() => {
        if (!isOpen) {
            clearPoll();
            setStep('ready');
            setSelectedFile(null);
            setJobId(null);
            setJobStatus(null);
            setProgress(0);
            setJobData({
                total_rows: 0,
                processed_rows: 0,
                success_count: 0,
                error_count: 0,
                error_log: [],
            });
        }
        return () => clearPoll();
    }, [isOpen]);

    const clearPoll = () => {
        if (pollTimerRef.current) {
            clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
        }
    };

    // Download Sample Template
    const handleDownloadTemplate = async (format) => {
        try {
            setDownloadingTemplate(format);
            const response = await API.get(`/imports/template/?entity=${entity}&format=${format}`, {
                responseType: 'blob',
            });

            const blob = new Blob([response.data]);
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;

            const contentDisposition = response.headers['content-disposition'];
            let filename = `${entity}_sample_template.${format}`;
            if (contentDisposition) {
                const matches = /filename="([^"]+)"/.exec(contentDisposition);
                if (matches && matches[1]) {
                    filename = matches[1];
                }
            }

            link.setAttribute('download', filename);
            document.body.appendChild(link);
            link.click();
            link.parentNode.removeChild(link);
            window.URL.revokeObjectURL(url);

            showToast(`Template (${format.toUpperCase()}) downloaded successfully!`, 'success');
        } catch (err) {
            showToast('Failed to download template. Please try again.', 'error');
        } finally {
            setDownloadingTemplate(null);
        }
    };

    // File selection
    const handleFileSelect = (file) => {
        if (!file) return;
        const ext = file.name.split('.').pop().toLowerCase();
        if (!['csv', 'xlsx', 'xls'].includes(ext)) {
            showToast('Please select a valid CSV (.csv) or Excel (.xlsx, .xls) file.', 'error');
            return;
        }
        if (file.size > 25 * 1024 * 1024) {
            showToast('File size exceeds the 25MB limit.', 'error');
            return;
        }
        setSelectedFile(file);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    };

    // Poll job status
    const pollStatus = async (id) => {
        try {
            const res = await API.get(`/imports/${id}/status/`);
            const data = res.data.success ? res.data.data : res.data;

            setJobStatus(data.status);
            setJobData(data);

            const total = data.total_rows || 1;
            const current = data.processed_rows || 0;
            const pct = Math.min(100, Math.round((current / total) * 100));
            setProgress(pct);

            if (['COMPLETED', 'PARTIAL', 'FAILED'].includes(data.status)) {
                clearPoll();
                setStep('finished');
                if (onImportSuccess && (data.status === 'COMPLETED' || data.status === 'PARTIAL')) {
                    onImportSuccess();
                }
            }
        } catch (err) {
            // Log silently and let polling retry
            console.error('Failed to poll import job status:', err);
        }
    };

    // Start Import Upload
    const handleStartImport = async () => {
        if (!selectedFile) return;

        try {
            setUploading(true);
            const formData = new FormData();
            formData.append('file', selectedFile);
            formData.append('entity_type', entity);

            const res = await API.post('/imports/upload/', formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });

            const job = res.data.data;
            setJobId(job.id);
            setJobStatus(job.status || 'PENDING');
            setJobData(job);
            setStep('importing');

            // If already completed synchronously
            if (['COMPLETED', 'PARTIAL', 'FAILED'].includes(job.status)) {
                setProgress(100);
                setStep('finished');
                if (onImportSuccess && (job.status === 'COMPLETED' || job.status === 'PARTIAL')) {
                    onImportSuccess();
                }
            } else {
                // Poll every 1s
                pollTimerRef.current = setInterval(() => pollStatus(job.id), 1000);
            }

            showToast('Import initiated successfully!', 'info');
        } catch (err) {
            const msg = err.response?.data?.error || err.response?.data?.message || 'Failed to start import.';
            showToast(msg, 'error');
        } finally {
            setUploading(false);
        }
    };

    // Download Error Report
    const handleDownloadErrors = async () => {
        if (!jobId) return;
        try {
            const response = await API.get(`/imports/${jobId}/errors/`, {
                responseType: 'blob',
            });
            const blob = new Blob([response.data]);
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `import_${jobId}_errors.csv`);
            document.body.appendChild(link);
            link.click();
            link.parentNode.removeChild(link);
            window.URL.revokeObjectURL(url);
            showToast('Error report downloaded.', 'success');
        } catch (err) {
            showToast('Failed to download error report.', 'error');
        }
    };

    if (!isOpen) return null;

    return (
        <div className="modal-overlay d-flex align-items-center justify-content-center position-fixed w-100 h-100 top-0 start-0 z-3 bg-dark bg-opacity-50">
            <div className="modal-card bg-white rounded-4 shadow-lg p-4 w-100" style={{ maxWidth: '640px', maxHeight: '90vh', overflowY: 'auto' }}>
                {/* Header */}
                <div className="modal-header d-flex justify-content-between align-items-center mb-3 pb-2 border-bottom">
                    <div>
                        <h5 className="modal-title font-weight-bold mb-0" style={{ color: '#2a1b4e' }}>
                            {modalTitle}
                        </h5>
                        <small className="text-muted">Fast bulk import via CSV or Excel (.xlsx)</small>
                    </div>
                    <button
                        type="button"
                        className="btn-close"
                        onClick={onClose}
                        disabled={step === 'importing'}
                        style={{ cursor: step === 'importing' ? 'not-allowed' : 'pointer' }}
                    ></button>
                </div>

                {/* Step 1: Ready to Upload */}
                {step === 'ready' && (
                    <div>
                        {/* Download Template Banner */}
                        <div className="p-3 mb-3 rounded-3" style={{ background: '#f8f5ff', border: '1px solid #ebd9fc' }}>
                            <div className="d-flex align-items-start gap-2 mb-2">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#9a55ff" strokeWidth="2" className="mt-1 flex-shrink-0">
                                    <circle cx="12" cy="12" r="10" />
                                    <line x1="12" y1="16" x2="12" y2="12" />
                                    <line x1="12" y1="8" x2="12.01" y2="8" />
                                </svg>
                                <div>
                                    <div className="fw-semibold text-dark" style={{ fontSize: '0.9rem' }}>
                                        Need the correct spreadsheet structure?
                                    </div>
                                    <div className="text-muted" style={{ fontSize: '0.8rem' }}>
                                        Download our sample template with column guidelines, format hints, and examples:
                                    </div>
                                </div>
                            </div>
                            <div className="d-flex gap-2 mt-2">
                                <button
                                    type="button"
                                    className="btn btn-sm btn-gradient-primary d-flex align-items-center gap-1 shadow-sm"
                                    onClick={() => handleDownloadTemplate('xlsx')}
                                    disabled={downloadingTemplate !== null}
                                    style={{
                                        background: 'linear-gradient(135deg, var(--primary-gradient-start, #da8cff) 0%, var(--primary-gradient-end, #9a55ff) 100%)',
                                        color: 'white',
                                        borderRadius: '6px',
                                        fontSize: '0.82rem',
                                        padding: '6px 14px'
                                    }}
                                >
                                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                                        <polyline points="7 10 12 15 17 10" />
                                        <line x1="12" y1="15" x2="12" y2="3" />
                                    </svg>
                                    {downloadingTemplate === 'xlsx' ? 'Generating Excel...' : 'Excel Template (.xlsx)'}
                                </button>
                                <button
                                    type="button"
                                    className="btn btn-sm btn-outline-primary d-flex align-items-center gap-1"
                                    onClick={() => handleDownloadTemplate('csv')}
                                    disabled={downloadingTemplate !== null}
                                    style={{
                                        borderRadius: '6px',
                                        fontSize: '0.82rem',
                                        padding: '6px 14px'
                                    }}
                                >
                                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                                        <polyline points="7 10 12 15 17 10" />
                                        <line x1="12" y1="15" x2="12" y2="3" />
                                    </svg>
                                    {downloadingTemplate === 'csv' ? 'Generating CSV...' : 'CSV Template (.csv)'}
                                </button>
                            </div>
                        </div>

                        {/* File Dropzone */}
                        <div
                            onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                            onDragLeave={() => setIsDragging(false)}
                            onDrop={handleDrop}
                            onClick={() => fileInputRef.current?.click()}
                            className="p-4 rounded-4 text-center cursor-pointer transition"
                            style={{
                                border: isDragging ? '2px dashed #9a55ff' : '2px dashed #d1d5db',
                                backgroundColor: isDragging ? '#faf5ff' : '#fafafa',
                                cursor: 'pointer',
                                transition: 'all 0.2s ease',
                            }}
                        >
                            <input
                                ref={fileInputRef}
                                type="file"
                                accept=".csv,.xlsx,.xls"
                                style={{ display: 'none' }}
                                onChange={(e) => handleFileSelect(e.target.files?.[0])}
                            />
                            <div className="mb-2">
                                <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#9a55ff" strokeWidth="1.5">
                                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                                    <polyline points="17 8 12 3 7 8" />
                                    <line x1="12" y1="3" x2="12" y2="15" />
                                </svg>
                            </div>
                            <div className="fw-semibold text-dark">
                                {selectedFile ? selectedFile.name : 'Choose a file or drag & drop it here'}
                            </div>
                            <small className="text-muted d-block mt-1">
                                {selectedFile
                                    ? `${(selectedFile.size / 1024).toFixed(1)} KB — Click to change`
                                    : 'Supports CSV, XLSX, XLS up to 25MB'}
                            </small>
                        </div>

                        {/* Actions */}
                        <div className="d-flex justify-content-end gap-2 mt-4 pt-2 border-top">
                            <button type="button" className="btn btn-light px-3" onClick={onClose}>
                                Cancel
                            </button>
                            <button
                                type="button"
                                className="btn btn-gradient-primary d-flex align-items-center gap-2 px-4 shadow-sm"
                                disabled={!selectedFile || uploading}
                                onClick={handleStartImport}
                                style={{ background: 'linear-gradient(135deg, var(--primary-gradient-start, #da8cff) 0%, var(--primary-gradient-end, #9a55ff) 100%)', color: 'white' }}
                            >
                                {uploading ? (
                                    <>
                                        <span className="spinner-border spinner-border-sm" role="status" />
                                        Uploading...
                                    </>
                                ) : (
                                    <>
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                            <polyline points="16 16 12 12 8 16" />
                                            <line x1="12" y1="12" x2="12" y2="21" />
                                            <path d="M20.39 18.39A5 5 0 0 0 18 9h-1.26A8 8 0 1 0 3 16.3" />
                                            <polyline points="16 16 12 12 8 16" />
                                        </svg>
                                        Start Import
                                    </>
                                )}
                            </button>
                        </div>
                    </div>
                )}

                {/* Step 2: In-Progress Polling */}
                {step === 'importing' && (
                    <div className="py-3">
                        <div className="text-center mb-3">
                            <div className="spinner-border text-primary mb-2" role="status" style={{ width: '2.5rem', height: '2.5rem' }}>
                                <span className="visually-hidden">Loading...</span>
                            </div>
                            <h6 className="fw-bold mb-1">Processing Import #{jobId}</h6>
                            <p className="text-muted small mb-0">
                                Parsing rows and importing records into database...
                            </p>
                        </div>

                        {/* Progress Bar */}
                        <div className="progress mb-3" style={{ height: '12px', borderRadius: '6px' }}>
                            <div
                                className="progress-bar progress-bar-striped progress-bar-animated"
                                role="progressbar"
                                style={{
                                    width: `${progress}%`,
                                    background: 'linear-gradient(135deg, #da8cff 0%, #9a55ff 100%)',
                                }}
                                aria-valuenow={progress}
                                aria-valuemin="0"
                                aria-valuemax="100"
                            />
                        </div>

                        {/* Metrics Counter */}
                        <div className="row g-2 text-center">
                            <div className="col-3">
                                <div className="p-2 rounded bg-light">
                                    <div className="fw-bold fs-6">{jobData.total_rows || 0}</div>
                                    <small className="text-muted" style={{ fontSize: '0.75rem' }}>Total</small>
                                </div>
                            </div>
                            <div className="col-3">
                                <div className="p-2 rounded bg-light">
                                    <div className="fw-bold fs-6">{jobData.processed_rows || 0}</div>
                                    <small className="text-muted" style={{ fontSize: '0.75rem' }}>Processed</small>
                                </div>
                            </div>
                            <div className="col-3">
                                <div className="p-2 rounded bg-success-subtle text-success">
                                    <div className="fw-bold fs-6">{jobData.success_count || 0}</div>
                                    <small style={{ fontSize: '0.75rem' }}>Imported</small>
                                </div>
                            </div>
                            <div className="col-3">
                                <div className="p-2 rounded bg-danger-subtle text-danger">
                                    <div className="fw-bold fs-6">{jobData.error_count || 0}</div>
                                    <small style={{ fontSize: '0.75rem' }}>Errors</small>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {/* Step 3: Finished (Completed / Partial / Failed) */}
                {step === 'finished' && (
                    <div className="py-2">
                        {/* Status Alert Banner */}
                        {jobStatus === 'COMPLETED' && (
                            <div className="alert alert-success d-flex align-items-center gap-2 mb-3">
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                                    <polyline points="22 4 12 14.01 9 11.01" />
                                </svg>
                                <div>
                                    <div className="fw-bold">Import Completed Successfully!</div>
                                    <div className="small">All {jobData.success_count} records have been imported.</div>
                                </div>
                            </div>
                        )}

                        {jobStatus === 'PARTIAL' && (
                            <div className="alert alert-warning d-flex align-items-center gap-2 mb-3">
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
                                    <line x1="12" y1="9" x2="12" y2="13" />
                                    <line x1="12" y1="17" x2="12.01" y2="17" />
                                </svg>
                                <div>
                                    <div className="fw-bold">Import Completed with Errors</div>
                                    <div className="small">
                                        {jobData.success_count} records imported, {jobData.error_count} rows were skipped due to errors.
                                    </div>
                                </div>
                            </div>
                        )}

                        {jobStatus === 'FAILED' && (
                            <div className="alert alert-danger d-flex align-items-center gap-2 mb-3">
                                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <circle cx="12" cy="12" r="10" />
                                    <line x1="15" y1="9" x2="9" y2="15" />
                                    <line x1="9" y1="9" x2="15" y2="15" />
                                </svg>
                                <div>
                                    <div className="fw-bold">Import Failed</div>
                                    <div className="small">The import could not be completed. Check the error log below.</div>
                                </div>
                            </div>
                        )}

                        {/* Metrics Counter Summary */}
                        <div className="row g-2 text-center mb-3">
                            <div className="col-4">
                                <div className="p-2 rounded bg-light border">
                                    <div className="fw-bold fs-6">{jobData.total_rows || 0}</div>
                                    <small className="text-muted">Total Rows</small>
                                </div>
                            </div>
                            <div className="col-4">
                                <div className="p-2 rounded bg-success-subtle text-success border border-success-subtle">
                                    <div className="fw-bold fs-6">{jobData.success_count || 0}</div>
                                    <small>Successful</small>
                                </div>
                            </div>
                            <div className="col-4">
                                <div className="p-2 rounded bg-danger-subtle text-danger border border-danger-subtle">
                                    <div className="fw-bold fs-6">{jobData.error_count || 0}</div>
                                    <small>Failed</small>
                                </div>
                            </div>
                        </div>

                        {/* Error Log Preview & CSV Download */}
                        {jobData.error_count > 0 && (
                            <div className="mb-3">
                                <div className="d-flex justify-content-between align-items-center mb-2">
                                    <h6 className="fw-bold mb-0 text-danger" style={{ fontSize: '0.875rem' }}>
                                        Error Details ({jobData.error_log?.length || jobData.error_count} issues)
                                    </h6>
                                    <button
                                        type="button"
                                        className="btn btn-sm btn-outline-danger d-flex align-items-center gap-1"
                                        onClick={handleDownloadErrors}
                                    >
                                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                                            <polyline points="7 10 12 15 17 10" />
                                            <line x1="12" y1="15" x2="12" y2="3" />
                                        </svg>
                                        Download Errors (.csv)
                                    </button>
                                </div>
                                <div className="border rounded-3 p-2 bg-light" style={{ maxHeight: '160px', overflowY: 'auto' }}>
                                    {jobData.error_log && jobData.error_log.length > 0 ? (
                                        jobData.error_log.slice(0, 10).map((err, idx) => (
                                            <div key={idx} className="small text-danger mb-1 pb-1 border-bottom border-light-subtle">
                                                <strong>Row {err.row}:</strong> {err.error}
                                            </div>
                                        ))
                                    ) : (
                                        <div className="small text-muted">See downloaded error CSV for details.</div>
                                    )}
                                    {jobData.error_log && jobData.error_log.length > 10 && (
                                        <div className="small text-muted mt-1 text-center">
                                            ...and {jobData.error_log.length - 10} more errors. Download CSV for the full report.
                                        </div>
                                    )}
                                </div>
                            </div>
                        )}

                        {/* Actions */}
                        <div className="d-flex justify-content-end gap-2 pt-2 border-top">
                            <button
                                type="button"
                                className="btn btn-light px-3"
                                onClick={() => {
                                    setStep('ready');
                                    setSelectedFile(null);
                                }}
                            >
                                Import Another
                            </button>
                            <button
                                type="button"
                                className="btn btn-gradient-primary px-4 shadow-sm"
                                onClick={onClose}
                                style={{ background: 'linear-gradient(135deg, var(--primary-gradient-start, #da8cff) 0%, var(--primary-gradient-end, #9a55ff) 100%)', color: 'white' }}
                            >
                                Done
                            </button>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
};

export default ImportModal;
