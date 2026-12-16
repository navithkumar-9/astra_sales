import { useEffect, useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import API from '../api/axios';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { getAvatarStyle } from '../utils/avatar';
import ImportButton from '../components/common/ImportButton';
import { userService } from '../services/userService';

const TeamList = () => {
    const { user } = useAuth();
    const { showToast } = useToast();
    const navigate = useNavigate();

    const [members, setMembers] = useState([]);
    const [loading, setLoading] = useState(true);
    const [page, setPage] = useState(1);
    const [totalCount, setTotalCount] = useState(0);
    const pageSize = 10;

    const [search, setSearch] = useState('');
    const [roleFilter, setRoleFilter] = useState('');
    const [statusFilter, setStatusFilter] = useState('');

    const [editingMember, setEditingMember] = useState(null);
    const [editForm, setEditForm] = useState({
        username: '',
        name: '',
        role: '',
        access_level: 'EDIT',
        is_active: true,
        password: '',
    });

    const [deletingMember, setDeletingMember] = useState(null);
    const [reassignConflict, setReassignConflict] = useState(null);
    const [reassignTarget, setReassignTarget] = useState('');
    const [eligibleUsers, setEligibleUsers] = useState([]);
    const [isDeleting, setIsDeleting] = useState(false);

    const isSuperAdmin = user?.role === 'SUPERADMIN';
    const isAdmin = user?.role === 'ADMIN';
    const canManage = (isSuperAdmin || isAdmin) && user?.access_level !== 'VIEW';

    const fetchMembers = useCallback(async (signal = undefined) => {
        setLoading(true);
        try {
            const res = await API.get(
                `/users/?page=${page}&page_size=${pageSize}&search=${encodeURIComponent(search)}&role=${roleFilter}&is_active=${statusFilter}`,
                signal ? { signal } : {}
            );
            if (signal?.aborted) return;
            const responseData = res.data.success ? res.data.data : res.data;
            if (responseData && responseData.results) {
                setMembers(responseData.results);
                setTotalCount(responseData.count || 0);
            } else {
                setMembers(Array.isArray(responseData) ? responseData : []);
                setTotalCount(Array.isArray(responseData) ? responseData.length : 0);
            }
        } catch (err) {
            if (err?.name === 'CanceledError' || err?.name === 'AbortError' || err?.code === 'ERR_CANCELED') {
                return;
            }
            showToast(err.response?.data?.error || 'Failed to fetch team members.', 'error');
        } finally {
            if (!signal?.aborted) {
                setLoading(false);
            }
        }
    }, [page, pageSize, search, roleFilter, statusFilter, showToast]);

    useEffect(() => {
        if (!canManage) {
            showToast('You do not have permission to view this page.', 'error');
            navigate('/dashboard');
        }
    }, [canManage, navigate, showToast]);

    useEffect(() => {
        const controller = new AbortController();
        const delayDebounce = setTimeout(() => {
            fetchMembers(controller.signal);
        }, 300);
        return () => {
            clearTimeout(delayDebounce);
            controller.abort();
        };
    }, [fetchMembers]);

    const handleEditClick = (member) => {
        setEditingMember(member);
        setEditForm({
            username: member.username,
            name: member.name || '',
            role: member.role,
            access_level: member.access_level || (member.role === 'SALES_REP' ? 'VIEW' : 'EDIT'),
            is_active: member.is_active,
            password: '',
        });
    };

    const handleEditSubmit = async (e) => {
        e.preventDefault();
        if (!editingMember) return;
        try {
            const payload = {
                username: editForm.username,
                name: editForm.name,
                role: editForm.role,
                is_active: editForm.is_active,
            };
            if (isSuperAdmin) {
                payload.access_level = editForm.access_level;
            }
            if (editForm.password) {
                payload.password = editForm.password;
            }

            const res = await API.put(`/users/${editingMember.id}/`, payload);
            if (res.data.success) {
                userService.invalidateSalesReps();
                showToast('Member updated successfully.', 'success');
                setEditingMember(null);
                fetchMembers();
            }
        } catch (err) {
            const errData = err.response?.data;
            const fieldError = errData?.errors ? Object.values(errData.errors).flat()[0] : null;
            const msg = fieldError || errData?.message || errData?.error || 'Failed to update member.';
            showToast(msg, 'error');
        }
    };

    const fetchEligibleUsers = async (excludeId) => {
        try {
            const res = await API.get('/users/?is_active=true&page_size=100');
            const data = res.data.success ? res.data.data : res.data;
            const list = data?.results || (Array.isArray(data) ? data : []);
            setEligibleUsers(list.filter(u => u.id !== excludeId));
        } catch {
            setEligibleUsers(members.filter(u => u.id !== excludeId && u.is_active));
        }
    };

    const handleDeleteClick = (member) => {
        if (member.id === user.id) {
            showToast('You cannot delete your own account!', 'error');
            return;
        }
        setReassignConflict(null);
        setReassignTarget('');
        setDeletingMember(member);
    };

    const handleDeleteConfirm = async () => {
        if (!deletingMember) return;
        setIsDeleting(true);
        try {
            const res = await API.delete(`/users/${deletingMember.id}/`);
            if (res.data.success) {
                userService.invalidateSalesReps();
                showToast('Member deleted successfully.', 'success');
                setDeletingMember(null);
                setReassignConflict(null);
                fetchMembers();
            }
        } catch (err) {
            if (err.response?.status === 409 && err.response?.data?.errors?.action_required === 'reassign_or_deactivate') {
                const info = err.response.data.errors;
                setReassignConflict({
                    enquiryCount: info.enquiry_count,
                    userId: info.user_id,
                    username: info.username,
                });
                fetchEligibleUsers(deletingMember.id);
            } else {
                const msg = err.response?.data?.message || err.response?.data?.error || 'Failed to delete member.';
                showToast(msg, 'error');
            }
        } finally {
            setIsDeleting(false);
        }
    };

    const handleReassignAndDelete = async () => {
        if (!deletingMember || !reassignTarget) return;
        setIsDeleting(true);
        try {
            const res = await API.delete(`/users/${deletingMember.id}/?reassign_to=${reassignTarget}`);
            if (res.data.success) {
                userService.invalidateSalesReps();
                showToast(res.data.message || 'Enquiries reassigned and member deleted.', 'success');
                setDeletingMember(null);
                setReassignConflict(null);
                fetchMembers();
            }
        } catch (err) {
            const msg = err.response?.data?.message || err.response?.data?.error || 'Failed to reassign and delete member.';
            showToast(msg, 'error');
        } finally {
            setIsDeleting(false);
        }
    };

    const handleDeactivate = async () => {
        if (!deletingMember) return;
        setIsDeleting(true);
        try {
            const res = await API.delete(`/users/${deletingMember.id}/?deactivate=true`);
            if (res.data.success) {
                userService.invalidateSalesReps();
                showToast(res.data.message || 'Member deactivated successfully.', 'success');
                setDeletingMember(null);
                setReassignConflict(null);
                fetchMembers();
            }
        } catch (err) {
            const msg = err.response?.data?.message || err.response?.data?.error || 'Failed to deactivate member.';
            showToast(msg, 'error');
        } finally {
            setIsDeleting(false);
        }
    };

    const getAllowedRoles = () => {
        if (isSuperAdmin || isAdmin) {
            return [
                { value: 'ADMIN', label: 'Admin' },
                { value: 'RFQ_TRACKER', label: 'RFQ Tracker' },
                { value: 'SALES_REP', label: 'Sales Rep' },
            ];
        }
        return [];
    };

    const getRoleBadgeClass = (role) => {
        switch (role) {
            case 'SUPERADMIN':
                return 'role-superadmin';
            case 'ADMIN':
                return 'role-admin';
            default:
                return 'role-member';
        }
    };

    const formatRoleName = (role) => {
        switch (role) {
            case 'SUPERADMIN': return 'Superadmin';
            case 'ADMIN': return 'Admin';
            case 'RFQ_TRACKER': return 'RFQ Tracker';
            case 'SALES_REP': return 'Sales Rep';
            default: return role;
        }
    };

    if (loading && members.length === 0) {
        return (
            <div className="d-flex flex-column align-items-center justify-content-center min-vh-50 mt-5">
                <div className="page-loader-spinner mb-3"></div>
                <div className="text-muted font-weight-bold">Loading team list...</div>
            </div>
        );
    }

    return (
        <div className="page container-fluid px-4 py-4">
            <div className="page-header d-flex justify-content-between align-items-center mb-4" style={{ background: 'linear-gradient(135deg, #ffffff 0%, #f8f5ff 100%)', padding: '1.5rem', borderRadius: '16px', boxShadow: '0 4px 20px rgba(154, 85, 255, 0.08)' }}>
                <div>
                    <h1 className="page-title h3 font-weight-bold mb-1" style={{ color: '#2a1b4e', letterSpacing: '-0.5px' }}>Team Members</h1>
                    <p className="page-subtitle text-muted mb-0" style={{ fontSize: '0.9rem' }}>Manage user accounts and role permissions</p>
                </div>
                {user?.access_level !== 'VIEW' && (
                    <div className="d-flex align-items-center gap-2">
                        <ImportButton 
                            entity="users" 
                            buttonText="Import Members" 
                            onImportSuccess={() => {
                                userService.invalidateSalesReps();
                                fetchMembers();
                            }} 
                            style={{ borderRadius: '50rem', padding: '10px 24px' }}
                        />
                        <button 
                            className="btn btn-gradient-primary d-flex align-items-center gap-2 border-0 shadow-sm rounded-pill px-4" 
                            onClick={() => navigate('/create-member')}
                            style={{ background: 'linear-gradient(135deg, #da8cff 0%, #9a55ff 100%)' }}
                        >
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                <line x1="12" y1="5" x2="12" y2="19" />
                                <line x1="5" y1="12" x2="19" y2="12" />
                            </svg>
                            Add Member
                        </button>
                    </div>
                )}
            </div>

            <div className="row g-3 mb-4 align-items-center">
                <div className="col-md-6">
                    <div className="input-group">
                        <span className="input-group-text bg-white border-end-0">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-muted">
                                <circle cx="11" cy="11" r="8" />
                                <line x1="21" y1="21" x2="16.65" y2="16.65" />
                            </svg>
                        </span>
                        <input
                            type="text"
                            className="form-control border-start-0 ps-0"
                            placeholder="Search by name or username..."
                            value={search}
                            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                        />
                    </div>
                </div>
                <div className="col-md-3">
                    <select
                        className="form-select text-secondary font-weight-bold"
                        value={roleFilter}
                        onChange={(e) => { setRoleFilter(e.target.value); setPage(1); }}
                    >
                        <option value="">All Roles</option>
                        <option value="SUPERADMIN">Superadmin</option>
                        <option value="ADMIN">Admin</option>
                        <option value="RFQ_TRACKER">RFQ Tracker</option>
                        <option value="SALES_REP">Sales Rep</option>
                    </select>
                </div>
                <div className="col-md-3">
                    <select
                        className="form-select text-secondary font-weight-bold"
                        value={statusFilter}
                        onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
                    >
                        <option value="">All Statuses</option>
                        <option value="true">Active</option>
                        <option value="false">Inactive</option>
                    </select>
                </div>
            </div>

            <div className="card shadow-sm border-0 overflow-hidden">
                <div className="table-responsive">
                    <table className="table table-hover mb-0 data-table">
                        <thead className="bg-light">
                            <tr>
                                <th className="text-uppercase text-secondary font-weight-bold">Member</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Username</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Role</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Access Level</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Status</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Joined</th>
                                <th className="text-uppercase text-secondary font-weight-bold">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {members.length === 0 ? (
                                <tr>
                                    <td colSpan="7" className="text-center p-5 text-muted">
                                        No team members found.
                                    </td>
                                </tr>
                            ) : (
                                members.map((member) => {
                                    const avatar = getAvatarStyle(member.username);
                                    const allowedToManage = (user?.access_level !== 'VIEW') && (isSuperAdmin 
                                        ? member.role !== 'SUPERADMIN' || member.id === user.id
                                        : member.role !== 'SUPERADMIN' && member.role !== 'ADMIN');

                                    return (
                                        <tr key={member.id}>
                                            <td className="align-middle">
                                                <div className="d-flex align-items-center gap-3">
                                                    <div 
                                                        className="avatar-circle shadow-sm flex-shrink-0"
                                                        style={{
                                                            width: '36px',
                                                            height: '36px',
                                                            background: avatar.bg,
                                                            color: avatar.text
                                                        }}
                                                    >
                                                        {(member.name || member.username).substring(0, 2).toUpperCase()}
                                                    </div>
                                                    <div>
                                                        <div className="font-weight-bold text-dark">{member.name || 'No Name'}</div>
                                                    </div>
                                                </div>
                                            </td>
                                            <td className="align-middle">{member.username}</td>
                                            <td className="align-middle">
                                                <span className={`badge rounded-pill ${getRoleBadgeClass(member.role)} px-3 py-2`}>
                                                    {formatRoleName(member.role)}
                                                </span>
                                            </td>
                                            <td className="align-middle">
                                                {member.access_level === 'EDIT' ? (
                                                    <span className="badge rounded-pill bg-success-subtle text-success border border-success-subtle px-3 py-2">
                                                        ✏️ Edit Access
                                                    </span>
                                                ) : (
                                                    <span className="badge rounded-pill bg-info-subtle text-primary border border-info-subtle px-3 py-2">
                                                        👁️ View Only
                                                    </span>
                                                )}
                                            </td>
                                            <td className="align-middle">
                                                <span className={`badge rounded-pill ${member.is_active ? 'bg-success-subtle text-success' : 'bg-danger-subtle text-danger'} px-3 py-2`}>
                                                    {member.is_active ? 'Active' : 'Inactive'}
                                                </span>
                                            </td>
                                            <td className="text-muted align-middle">
                                                {member.date_joined ? new Date(member.date_joined).toLocaleDateString(undefined, {
                                                    year: 'numeric',
                                                    month: 'short',
                                                    day: 'numeric'
                                                }) : '-'}
                                            </td>
                                            <td className="align-middle">
                                                {allowedToManage ? (
                                                    <div className="d-flex gap-2">
                                                        <button 
                                                            className="btn btn-link text-secondary p-1 text-decoration-none" 
                                                            onClick={() => handleEditClick(member)}
                                                            title="Edit Member"
                                                        >
                                                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                                                <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
                                                                <path d="M18.5 2.5a2.121 2.121 0 1 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
                                                            </svg>
                                                        </button>
                                                        {member.id !== user.id && (
                                                            <button 
                                                                className="btn btn-link text-danger p-1 text-decoration-none" 
                                                                onClick={() => handleDeleteClick(member)}
                                                                title="Delete Member"
                                                            >
                                                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                                                    <polyline points="3 6 5 6 21 6" />
                                                                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                                                                    <line x1="10" y1="11" x2="10" y2="17" />
                                                                    <line x1="14" y1="11" x2="14" y2="17" />
                                                                </svg>
                                                            </button>
                                                        )}
                                                    </div>
                                                ) : (
                                                    <span className="text-muted small">View-only</span>
                                                )}
                                            </td>
                                        </tr>
                                    );
                                })
                            )}
                        </tbody>

                    </table>
                </div>
                {totalCount > pageSize && (
                    <div className="pagination">
                        <button 
                            className="pagination-btn" 
                            disabled={page === 1} 
                            onClick={() => setPage(prev => Math.max(prev - 1, 1))}
                        >
                            Previous
                        </button>
                        <span className="pagination-info">
                            Page {page} of {Math.ceil(totalCount / pageSize)} ({totalCount} items)
                        </span>
                        <button 
                            className="pagination-btn" 
                            disabled={page >= Math.ceil(totalCount / pageSize)} 
                            onClick={() => setPage(prev => prev + 1)}
                        >
                            Next
                        </button>
                    </div>
                )}
            </div>

            {editingMember && (
                <div className="modal-overlay d-flex align-items-center justify-content-center position-fixed w-100 h-100 top-0 start-0 z-3 bg-dark bg-opacity-50">
                    <div className="modal-card bg-white rounded shadow-lg p-4 w-100" style={{ maxWidth: '500px' }}>
                        <div className="modal-header d-flex justify-content-between align-items-center mb-4 pb-2 border-bottom">
                            <h5 className="mb-0 font-weight-bold">Edit Team Member</h5>
                            <button className="btn-close" onClick={() => setEditingMember(null)}></button>
                        </div>
                        <form onSubmit={handleEditSubmit}>
                            <div className="mb-3">
                                <label className="form-label font-weight-bold text-secondary">Username</label>
                                <input 
                                    type="text" 
                                    className="form-control" 
                                    value={editForm.username}
                                    onChange={(e) => setEditForm({ ...editForm, username: e.target.value })}
                                    required 
                                />
                            </div>
                            <div className="mb-3">
                                <label className="form-label font-weight-bold text-secondary">Full Name</label>
                                <input 
                                    type="text" 
                                    className="form-control" 
                                    value={editForm.name}
                                    onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
                                />
                            </div>
                            {editingMember.id !== user.id && (
                                <div className="mb-3">
                                    <label className="form-label font-weight-bold text-secondary">Role</label>
                                    <select 
                                        className="form-select bg-light" 
                                        value={editForm.role}
                                        onChange={(e) => setEditForm({ ...editForm, role: e.target.value })}
                                        required
                                    >
                                        {getAllowedRoles().map((role) => (
                                            <option key={role.value} value={role.value}>
                                                {role.label}
                                            </option>
                                        ))}
                                    </select>
                                </div>
                            )}
                            {isSuperAdmin && (
                                <div className="mb-3">
                                    <label className="form-label font-weight-bold text-secondary">Access Privilege Level</label>
                                    <div className="d-flex gap-2 mb-1">
                                        <button
                                            type="button"
                                            className={`btn btn-sm flex-fill font-weight-semibold ${editForm.access_level === 'EDIT' ? 'btn-success text-white shadow-sm' : 'btn-outline-secondary'}`}
                                            onClick={() => setEditForm({ ...editForm, access_level: 'EDIT' })}
                                        >
                                            ✏️ Edit Access (Full CRUD)
                                        </button>
                                        <button
                                            type="button"
                                            className={`btn btn-sm flex-fill font-weight-semibold ${editForm.access_level === 'VIEW' ? 'btn-primary text-white shadow-sm' : 'btn-outline-secondary'}`}
                                            onClick={() => setEditForm({ ...editForm, access_level: 'VIEW' })}
                                        >
                                            👁️ View Only Access
                                        </button>
                                    </div>
                                    <small className="text-muted" style={{ fontSize: '0.78rem' }}>
                                        {editForm.access_level === 'EDIT'
                                            ? 'User can create, edit, update, and delete data according to their role privileges.'
                                            : 'User has strictly read-only access across all pages. Creating and editing are blocked.'}
                                    </small>
                                </div>
                            )}
                            <div className="mb-3">

                                <label className="form-label font-weight-bold text-secondary">New Password (leave blank to keep current)</label>
                                <input 
                                    type="password" 
                                    className="form-control" 
                                    placeholder="Enter new password"
                                    value={editForm.password}
                                    onChange={(e) => setEditForm({ ...editForm, password: e.target.value })}
                                />
                            </div>
                            {editingMember.id !== user.id && (
                                <div className="mb-4 form-check">
                                    <input 
                                        type="checkbox" 
                                        className="form-check-input"
                                        id="edit-is-active"
                                        checked={editForm.is_active}
                                        onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })}
                                    />
                                    <label htmlFor="edit-is-active" className="form-check-label cursor-pointer">
                                        Account is Active
                                    </label>
                                </div>
                            )}
                            <div className="d-flex justify-content-end gap-2">
                                <button type="button" className="btn-cancel-white" onClick={() => setEditingMember(null)}>
                                    Cancel
                                </button>
                                <button type="submit" className="btn btn-gradient-primary border-0 shadow-sm text-white">
                                    Save Changes
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}

            {deletingMember && (
                <div className="modal-overlay d-flex align-items-center justify-content-center position-fixed w-100 h-100 top-0 start-0 z-3 bg-dark bg-opacity-50">
                    <div className="modal-card bg-white rounded shadow-lg p-4 w-100" style={{ maxWidth: reassignConflict ? '500px' : '420px' }}>
                        <div className="modal-header d-flex justify-content-between align-items-center mb-3">
                            <h5 className="mb-0 font-weight-bold text-danger">
                                {reassignConflict ? 'Reassign Enquiries or Deactivate' : 'Delete Team Member'}
                            </h5>
                            <button className="btn-close" onClick={() => { setDeletingMember(null); setReassignConflict(null); }}></button>
                        </div>

                        {reassignConflict ? (
                            <div>
                                <div className="alert alert-warning mb-3 py-2 px-3 small" style={{ backgroundColor: '#fff3cd', borderColor: '#ffeeba', color: '#856404', borderRadius: '8px' }}>
                                    <strong>Cannot delete directly:</strong> <strong>{deletingMember.name || deletingMember.username}</strong> is assigned as Sales Rep on <strong>{reassignConflict.enquiryCount}</strong> {reassignConflict.enquiryCount === 1 ? 'enquiry' : 'enquiries'}.
                                </div>

                                <div className="mb-3 p-3 rounded" style={{ background: '#f8f9fa', border: '1px solid #e9ecef' }}>
                                    <label className="form-label font-weight-bold text-dark small mb-1">
                                        Option 1: Reassign Enquiries & Delete
                                    </label>
                                    <p className="text-muted small mb-2">
                                        Transfer all {reassignConflict.enquiryCount} enquiries to another team member, then permanently delete this user.
                                    </p>
                                    <select 
                                        className="form-select form-select-sm mb-2" 
                                        value={reassignTarget}
                                        onChange={(e) => setReassignTarget(e.target.value)}
                                    >
                                        <option value="">-- Select Team Member to Reassign --</option>
                                        {eligibleUsers.map((u) => (
                                            <option key={u.id} value={u.id}>
                                                {u.name ? `${u.name} (${u.username} - ${u.role})` : `${u.username} (${u.role})`}
                                            </option>
                                        ))}
                                    </select>
                                    <button
                                        type="button"
                                        className="btn btn-gradient-primary btn-sm w-100 shadow-sm"
                                        disabled={!reassignTarget || isDeleting}
                                        onClick={handleReassignAndDelete}
                                        style={{ background: 'linear-gradient(135deg, var(--primary-gradient-start, #da8cff) 0%, var(--primary-gradient-end, #9a55ff) 100%)', color: 'white' }}
                                    >
                                        {isDeleting ? 'Processing...' : 'Reassign All Enquiries & Delete Member'}
                                    </button>
                                </div>

                                <div className="mb-3 p-3 rounded" style={{ background: '#f8f9fa', border: '1px solid #e9ecef' }}>
                                    <label className="form-label font-weight-bold text-dark small mb-1">
                                        Option 2: Deactivate User (Recommended)
                                    </label>
                                    <p className="text-muted small mb-2">
                                        Disables login access while preserving all enquiry references and audit trails intact.
                                    </p>
                                    <button
                                        type="button"
                                        className="btn btn-warning btn-sm w-100 shadow-sm"
                                        disabled={isDeleting}
                                        onClick={handleDeactivate}
                                    >
                                        {isDeleting ? 'Processing...' : 'Deactivate Member Instead'}
                                    </button>
                                </div>

                                <div className="d-flex justify-content-end mt-3">
                                    <button 
                                        type="button" 
                                        className="btn-cancel-white" 
                                        onClick={() => { setDeletingMember(null); setReassignConflict(null); }}
                                    >
                                        Cancel
                                    </button>
                                </div>
                            </div>
                        ) : (
                            <>
                                <div className="mb-4">
                                    <p className="mb-1">Are you sure you want to delete <strong>{deletingMember.name || deletingMember.username}</strong>?</p>
                                    <p className="text-muted small mb-0">This action is permanent and cannot be undone.</p>
                                </div>
                                <div className="d-flex justify-content-end gap-2">
                                    <button 
                                        type="button" 
                                        className="btn-cancel-white" 
                                        onClick={() => setDeletingMember(null)}
                                        disabled={isDeleting}
                                    >
                                        Cancel
                                    </button>
                                    <button 
                                        type="button" 
                                        className="btn btn-danger border-0 shadow-sm" 
                                        onClick={handleDeleteConfirm}
                                        disabled={isDeleting}
                                    >
                                        {isDeleting ? 'Deleting...' : 'Confirm Delete'}
                                    </button>
                                </div>
                            </>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
};

export default TeamList;
