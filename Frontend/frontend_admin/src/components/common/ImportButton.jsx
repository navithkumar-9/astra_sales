/* eslint-disable no-unused-vars */
import { useState } from 'react';
import ImportModal from './ImportModal';

const ImportButton = ({
    entity = 'enquiries',
    buttonText = 'Import',
    onImportSuccess,
    className = '',
    style = {},
}) => {
    const [isModalOpen, setIsModalOpen] = useState(false);

    return (
        <>
            <button
                type="button"
                className={`btn btn-gradient-primary d-flex align-items-center gap-2 border-0 shadow-sm ${className}`}
                onClick={() => setIsModalOpen(true)}
                style={{
                    background: 'linear-gradient(135deg, var(--primary-gradient-start, #da8cff) 0%, var(--primary-gradient-end, #9a55ff) 100%)',
                    color: 'white',
                    fontWeight: '600',
                    padding: '10px 18px',
                    borderRadius: '10px',
                    transition: 'all 0.2s ease',
                    ...style,
                }}
            >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                </svg>
                {buttonText}
            </button>

            <ImportModal
                isOpen={isModalOpen}
                onClose={() => setIsModalOpen(false)}
                entity={entity}
                onImportSuccess={onImportSuccess}
            />
        </>
    );
};

export default ImportButton;
