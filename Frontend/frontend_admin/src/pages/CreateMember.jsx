/* eslint-disable no-unused-vars, react-hooks/exhaustive-deps, react-hooks/rules-of-hooks */
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import API from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getAvatarStyle } from '../utils/avatar';

const ROLE_DESCRIPTIONS = {
    ADMIN: {
        title: 'Admin',
        icon: 'bi-shield-check',
        color: '#6b21a8',
        bg: '#f3e8ff',
        border: '#e9d5ff',
        description: 'Full administrative access to manage master data, team members, and view all system reports.',
        permissions: [
            'Create & manage Team Members (Admin, RFQ Tracker, Sales Rep)',
            'Full access to Master Data settings (SBU, Division, FG, RFQ, Customer)',
            'View all pipeline pages, enquiry tracker, and analytics',
            'Export Excel reports and view performance dashboards'
        ]
    },
    RFQ_TRACKER: {
        title: 'RFQ Tracker',
        icon: 'bi-kanban',
        color: '#0284c7',
        bg: '#f0f9ff',
        border: '#bae6fd',
        description: 'Operational lead responsible for tracking and editing enquiries through all RFQ pipeline stages.',
        permissions: [
            'Edit details in Engineering Estimation, Costing, and Sales stages',
            'Move enquiries forward/backward across pipeline stages',
            'Full access to Kanban board and pipeline management',
            'View sales representative performance reports'
        ]
    },
    SALES_REP: {
        title: 'Sales Representative',
        icon: 'bi-person-badge',
        color: '#c2410c',
        bg: '#fff7ed',
        border: '#ffedd5',
        description: 'Field sales representative handling assigned customer enquiries and quotations.',
        permissions: [
            'Edit assigned enquiries in Pending with Sales & Sales to Quote',
            'Update Transcon, L1 Values, Quote Values, and PO details',
            'View assigned enquiry list and individual performance stats',
            'Submit quotations and upload RFQ / PO documents'
        ]
    }
};

const CreateMember = () => {
    const { user } = useAuth();
    const { showToast } = useToast();
    const navigate = useNavigate();

    const [form, setForm] = useState({
        username: '',
        name: '',
        role: 'ADMIN',
        access_level: 'EDIT',
        password: '',
    });
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false);

    const isSuperAdmin = user?.role === 'SUPERADMIN';
    const isAdmin = user?.role === 'ADMIN';
    const canManage = isSuperAdmin || isAdmin;

    const handleRoleSelect = (roleKey) => {
        // Sales Reps default to VIEW access; Admins and RFQ Trackers default to EDIT access
        const defaultAccess = roleKey === 'SALES_REP' ? 'VIEW' : 'EDIT';
        setForm(prev => ({
            ...prev,
            role: roleKey,
            access_level: defaultAccess,
        }));
    };


    useEffect(() => {
        if (!canManage) {
            showToast('You do not have permission to access this page.', 'error');
            navigate('/dashboard');
        }
    }, [user, navigate]);

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!form.username.trim()) {
            showToast('Please enter a valid username.', 'warning');
            return;
        }
        if (!form.password || form.password.length < 6) {
            showToast('Password must be at least 6 characters long.', 'warning');
            return;
        }

        setLoading(true);
        try {
            const res = await API.post('/users/', form);
            if (res.data.success) {
                showToast('Team member created successfully!', 'success');
                navigate('/team');
            }
        } catch (err) {
            const errorMsg = err.response?.data?.error || err.response?.data?.errors?.non_field_errors?.[0] || 'Failed to create member.';
            showToast(errorMsg, 'error');
        } finally {
            setLoading(false);
        }
    };

    const allowedRoles = ['ADMIN', 'RFQ_TRACKER', 'SALES_REP'];
    const selectedRoleInfo = ROLE_DESCRIPTIONS[form.role] || ROLE_DESCRIPTIONS.ADMIN;
    const avatarStyle = getAvatarStyle(form.username || 'User');

    return (
        <div className="page container-fluid px-4 py-4">
            {/* Header Section */}
            <div className="page-header d-flex justify-content-between align-items-center mb-4" style={{ background: 'linear-gradient(135deg, #ffffff 0%, #f8f5ff 100%)', padding: '1.5rem 2rem', borderRadius: '16px', boxShadow: '0 4px 20px rgba(154, 85, 255, 0.08)', border: '1px solid rgba(154, 85, 255, 0.12)' }}>
                <div>
                    <div className="d-flex align-items-center gap-2 mb-1">
                        <span className="badge rounded-pill" style={{ backgroundColor: 'rgba(154, 85, 255, 0.12)', color: '#9a55ff', fontSize: '0.75rem', fontWeight: 700, padding: '5px 12px' }}>
                            TEAM MANAGEMENT
                        </span>
                        <span className="text-muted small">• Logged in as <strong style={{ color: '#2a1b4e' }}>{user?.name || user?.username} ({user?.role})</strong></span>
                    </div>
                    <h1 className="page-title h3 font-weight-bold mb-0" style={{ color: '#2a1b4e', letterSpacing: '-0.5px' }}>Create Team Member</h1>
                    <p className="page-subtitle text-muted mb-0 mt-1" style={{ fontSize: '0.88rem' }}>Add a new user account with defined system roles and access privileges</p>
                </div>
                <button
                    type="button"
                    className="btn btn-outline-secondary rounded-pill px-4 font-weight-semibold shadow-sm d-inline-flex align-items-center gap-2"
                    onClick={() => navigate('/team')}
                    style={{ fontSize: '0.85rem', borderColor: '#d1d5db', color: '#4b5563' }}
                >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <line x1="19" y1="12" x2="5" y2="12" />
                        <polyline points="12 19 5 12 12 5" />
                    </svg>
                    Back to Team List
                </button>
            </div>

            {/* Main Content Grid */}
            <div className="row g-4">
                {/* Left Column: Form Card */}
                <div className="col-lg-7">
                    <div className="card border-0 shadow-sm" style={{ borderRadius: '16px', background: '#ffffff', overflow: 'hidden' }}>
                        <div className="card-header border-0 bg-transparent pt-4 px-4 pb-2 d-flex align-items-center justify-content-between">
                            <div className="d-flex align-items-center gap-3">
                                <div className="avatar-circle shadow-sm" style={{ width: '44px', height: '44px', background: avatarStyle.bg, color: avatarStyle.text, fontWeight: 700, fontSize: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: '50%' }}>
                                    {(form.name || form.username || 'U').substring(0, 2).toUpperCase()}
                                </div>
                                <div>
                                    <h5 className="font-weight-bold mb-0" style={{ color: '#2a1b4e', fontSize: '1.1rem' }}>Account Information</h5>
                                    <span className="text-muted small">Enter user credentials and select access level</span>
                                </div>
                            </div>
                        </div>

                        <div className="card-body p-4">
                            <form onSubmit={handleSubmit}>
                                {/* Account Credentials Section */}
                                <div className="mb-4">
                                    <div className="text-secondary small font-weight-bold text-uppercase mb-3" style={{ letterSpacing: '0.6px', fontSize: '0.75rem' }}>
                                        1. Personal & Sign-in Credentials
                                    </div>
                                    <div className="row g-3">
                                        <div className="col-md-6">
                                            <label className="form-label font-weight-semibold text-secondary small uppercase" style={{ letterSpacing: '0.4px' }}>
                                                Username <span className="text-danger">*</span>
                                            </label>
                                            <div className="input-group">
                                                <span className="input-group-text bg-light border-0 text-muted" style={{ borderRadius: '10px 0 0 10px' }}>@</span>
                                                <input
                                                    type="text"
                                                    className="form-control border-0 shadow-sm"
                                                    style={{ padding: '0.75rem 1rem', borderRadius: '0 10px 10px 0', backgroundColor: '#fafbfc' }}
                                                    placeholder="john_doe"
                                                    value={form.username}
                                                    onChange={(e) => setForm({ ...form, username: e.target.value.toLowerCase().replace(/\s+/g, '') })}
                                                    required
                                                />
                                            </div>
                                        </div>
                                        <div className="col-md-6">
                                            <label className="form-label font-weight-semibold text-secondary small uppercase" style={{ letterSpacing: '0.4px' }}>
                                                Full Name
                                            </label>
                                            <input
                                                type="text"
                                                className="form-control border-0 shadow-sm"
                                                style={{ padding: '0.75rem 1rem', borderRadius: '10px', backgroundColor: '#fafbfc' }}
                                                placeholder="John Doe"
                                                value={form.name}
                                                onChange={(e) => setForm({ ...form, name: e.target.value })}
                                            />
                                        </div>
                                    </div>
                                </div>

                                {/* Role Selection Section */}
                                <div className="mb-4">
                                    <div className="text-secondary small font-weight-bold text-uppercase mb-3" style={{ letterSpacing: '0.6px', fontSize: '0.75rem' }}>
                                        2. Assign System Role
                                    </div>
                                    <div className="row g-3">
                                        {allowedRoles.map((roleKey) => {
                                            const rInfo = ROLE_DESCRIPTIONS[roleKey];
                                            const isSelected = form.role === roleKey;
                                            return (
                                                <div key={roleKey} className="col-md-4">
                                                    <div
                                                        className="p-3 cursor-pointer text-center"
                                                        style={{
                                                            borderRadius: '12px',
                                                            border: isSelected ? `2px solid ${rInfo.color}` : '1px solid #e5e7eb',
                                                            backgroundColor: isSelected ? rInfo.bg : '#ffffff',
                                                            transition: 'all 0.2s ease',
                                                            boxShadow: isSelected ? `0 4px 12px ${rInfo.border}` : 'none'
                                                        }}
                                                        onClick={() => handleRoleSelect(roleKey)}
                                                    >
                                                        <div className="d-flex align-items-center justify-content-center mb-2">
                                                            <span
                                                                className="badge rounded-circle p-2"
                                                                style={{ backgroundColor: isSelected ? rInfo.color : '#f3f4f6', color: isSelected ? '#ffffff' : '#6b7280', fontSize: '1rem', width: '36px', height: '36px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
                                                            >
                                                                {roleKey === 'ADMIN' ? '⚡' : roleKey === 'RFQ_TRACKER' ? '📋' : '💼'}
                                                            </span>
                                                        </div>
                                                        <div className="font-weight-bold mb-1" style={{ color: isSelected ? rInfo.color : '#374151', fontSize: '0.9rem' }}>
                                                            {rInfo.title}
                                                        </div>
                                                        {isSelected && (
                                                            <span className="badge rounded-pill bg-success-subtle text-success" style={{ fontSize: '0.65rem' }}>
                                                                Selected
                                                            </span>
                                                        )}
                                                    </div>
                                                </div>
                                            );
                                        })}
                                    </div>
                                </div>

                                {/* Access Level Section */}
                                <div className="mb-4">
                                    <div className="d-flex justify-content-between align-items-center mb-3">
                                        <div className="text-secondary small font-weight-bold text-uppercase" style={{ letterSpacing: '0.6px', fontSize: '0.75rem' }}>
                                            3. Access Privilege Level
                                        </div>
                                        <span className="badge bg-light text-secondary border small">
                                            {form.role === 'SALES_REP' ? 'Defaults to View for Sales Rep' : 'Defaults to Edit'}
                                        </span>
                                    </div>
                                    <div className="row g-3">
                                        {/* Edit Access Card */}
                                        <div className="col-md-6">
                                            <div
                                                className="p-3 cursor-pointer h-100"
                                                style={{
                                                    borderRadius: '12px',
                                                    border: form.access_level === 'EDIT' ? '2px solid #10b981' : '1px solid #e5e7eb',
                                                    backgroundColor: form.access_level === 'EDIT' ? '#ecfdf5' : '#ffffff',
                                                    transition: 'all 0.2s ease',
                                                    boxShadow: form.access_level === 'EDIT' ? '0 4px 12px rgba(16, 185, 129, 0.15)' : 'none'
                                                }}
                                                onClick={() => setForm({ ...form, access_level: 'EDIT' })}
                                            >
                                                <div className="d-flex justify-content-between align-items-center mb-1">
                                                    <span className="font-weight-bold" style={{ color: form.access_level === 'EDIT' ? '#047857' : '#374151', fontSize: '0.95rem' }}>
                                                        ✏️ Edit Access (Full CRUD)
                                                    </span>
                                                    {form.access_level === 'EDIT' && (
                                                        <span className="badge rounded-pill bg-success text-white" style={{ fontSize: '0.65rem' }}>Active</span>
                                                    )}
                                                </div>
                                                <p className="text-muted small mb-0" style={{ fontSize: '0.8rem', lineHeight: 1.4 }}>
                                                    User can create, edit, update and delete data according to their role privileges.
                                                </p>
                                            </div>
                                        </div>
                                        {/* View Access Card */}
                                        <div className="col-md-6">
                                            <div
                                                className="p-3 cursor-pointer h-100"
                                                style={{
                                                    borderRadius: '12px',
                                                    border: form.access_level === 'VIEW' ? '2px solid #6366f1' : '1px solid #e5e7eb',
                                                    backgroundColor: form.access_level === 'VIEW' ? '#eef2ff' : '#ffffff',
                                                    transition: 'all 0.2s ease',
                                                    boxShadow: form.access_level === 'VIEW' ? '0 4px 12px rgba(99, 102, 241, 0.15)' : 'none'
                                                }}
                                                onClick={() => setForm({ ...form, access_level: 'VIEW' })}
                                            >
                                                <div className="d-flex justify-content-between align-items-center mb-1">
                                                    <span className="font-weight-bold" style={{ color: form.access_level === 'VIEW' ? '#4338ca' : '#374151', fontSize: '0.95rem' }}>
                                                        👁️ View Access (Read-Only)
                                                    </span>
                                                    {form.access_level === 'VIEW' && (
                                                        <span className="badge rounded-pill bg-primary text-white" style={{ fontSize: '0.65rem' }}>Active</span>
                                                    )}
                                                </div>
                                                <p className="text-muted small mb-0" style={{ fontSize: '0.8rem', lineHeight: 1.4 }}>
                                                    User can strictly view pages and reports. All creating, editing, and deleting are blocked.
                                                </p>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                {/* Security Section */}
                                <div className="mb-4">
                                    <div className="text-secondary small font-weight-bold text-uppercase mb-3" style={{ letterSpacing: '0.6px', fontSize: '0.75rem' }}>
                                        4. Password Security
                                    </div>

                                    <div className="row">
                                        <div className="col-md-12">
                                            <label className="form-label font-weight-semibold text-secondary small uppercase" style={{ letterSpacing: '0.4px' }}>
                                                Password <span className="text-danger">*</span>
                                            </label>
                                            <div className="input-group">
                                                <input
                                                    type={showPassword ? 'text' : 'password'}
                                                    className="form-control border-0 shadow-sm"
                                                    style={{ padding: '0.75rem 1rem', borderRadius: '10px 0 0 10px', backgroundColor: '#fafbfc' }}
                                                    placeholder="Minimum 6 characters"
                                                    value={form.password}
                                                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                                                    required
                                                />
                                                <button
                                                    type="button"
                                                    className="btn bg-light border-0 text-secondary"
                                                    style={{ borderRadius: '0 10px 10px 0' }}
                                                    onClick={() => setShowPassword(!showPassword)}
                                                    title={showPassword ? 'Hide Password' : 'Show Password'}
                                                >
                                                    {showPassword ? '🙈' : '👁️'}
                                                </button>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                {/* Action Buttons */}
                                <div className="d-flex gap-3 justify-content-end pt-3 border-top">
                                    <button
                                        type="button"
                                        className="btn btn-light rounded-pill px-4 font-weight-semibold text-secondary"
                                        onClick={() => navigate('/team')}
                                    >
                                        Cancel
                                    </button>
                                    <button
                                        type="submit"
                                        className="btn btn-gradient-primary rounded-pill px-5 font-weight-semibold border-0 text-white shadow-sm"
                                        disabled={loading}
                                        style={{ background: 'linear-gradient(135deg, #da8cff 0%, #9a55ff 100%)', minWidth: '160px' }}
                                    >
                                        {loading ? (
                                            <span className="spinner-border spinner-border-sm me-2" role="status"></span>
                                        ) : null}
                                        Create Member
                                    </button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>

                {/* Right Column: Role Overview & Permissions */}
                <div className="col-lg-5">
                    <div
                        className="card border-0 shadow-sm h-100"
                        style={{
                            borderRadius: '16px',
                            background: `linear-gradient(135deg, #ffffff 0%, ${selectedRoleInfo.bg} 100%)`,
                            borderLeft: `4px solid ${selectedRoleInfo.color}`
                        }}
                    >
                        <div className="card-body p-4">
                            <div className="d-flex align-items-center gap-3 mb-3">
                                <span
                                    className="badge rounded-circle p-3 shadow-sm"
                                    style={{ backgroundColor: selectedRoleInfo.color, color: '#ffffff', fontSize: '1.2rem' }}
                                >
                                    {form.role === 'ADMIN' ? '⚡' : form.role === 'RFQ_TRACKER' ? '📋' : '💼'}
                                </span>
                                <div>
                                    <h5 className="font-weight-bold mb-0" style={{ color: selectedRoleInfo.color }}>
                                        {selectedRoleInfo.title} Role Overview
                                    </h5>
                                    <span className="text-muted small">Permissions for newly created user</span>
                                </div>
                            </div>

                            <p className="text-secondary small mb-4" style={{ lineHeight: 1.6 }}>
                                {selectedRoleInfo.description}
                            </p>

                            <h6 className="font-weight-bold mb-3 uppercase small text-secondary" style={{ letterSpacing: '0.5px' }}>
                                Granted Access & Capabilities
                            </h6>

                            <div className="d-flex align-items-center justify-content-between p-3 bg-white rounded-lg shadow-sm mb-3 border">
                                <div className="d-flex align-items-center gap-2">
                                    <span style={{ fontSize: '1.2rem' }}>{form.access_level === 'EDIT' ? '✏️' : '👁️'}</span>
                                    <div>
                                        <div className="font-weight-bold small text-dark">
                                            {form.access_level === 'EDIT' ? 'Edit Access Mode' : 'View-Only Access Mode'}
                                        </div>
                                        <div className="text-muted" style={{ fontSize: '0.75rem' }}>
                                            {form.access_level === 'EDIT' ? 'Allowed full CRUD according to role' : 'Restricted to read-only viewing'}
                                        </div>
                                    </div>
                                </div>
                                <span className={`badge ${form.access_level === 'EDIT' ? 'bg-success' : 'bg-primary'}`}>
                                    {form.access_level === 'EDIT' ? 'Full CRUD' : 'Read-Only'}
                                </span>
                            </div>

                            <div className="d-flex flex-column gap-2 mb-4">

                                {selectedRoleInfo.permissions.map((perm, idx) => (
                                    <div key={idx} className="d-flex align-items-start gap-2 bg-white p-3 rounded-lg shadow-sm border-0">
                                        <span className="text-success font-weight-bold">✓</span>
                                        <span className="small text-dark font-weight-medium" style={{ lineHeight: 1.4 }}>{perm}</span>
                                    </div>
                                ))}
                            </div>

                            <div className="p-3 bg-white rounded-lg border-0 shadow-sm text-center mt-auto">
                                <div className="small text-muted mb-1">Account Creation Authority</div>
                                <div className="font-weight-bold text-dark small">
                                    {isSuperAdmin ? '👑 Superadmin (All Creator Privileges)' : '⚡ Admin (Standard Manager Privileges)'}
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default CreateMember;
