/**
 * Utility functions for resolving document URLs and downloading files.
 * Handles local Docker dev, host domain, and live production environments seamlessly.
 */

export const getFileName = (url) => {
    if (!url) return '';
    try {
        const cleanUrl = url.split('?')[0];
        const parts = cleanUrl.split('/');
        return decodeURIComponent(parts[parts.length - 1]);
    } catch {
        return 'document';
    }
};

export const getFileUrl = (url) => {
    if (!url) return '#';
    
    // If url is an absolute string containing backend container name like http://backend:8000/media/...
    if (url.startsWith('http://') || url.startsWith('https://')) {
        try {
            const parsed = new URL(url);
            if (parsed.pathname.startsWith('/media/')) {
                return parsed.pathname;
            }
        } catch {
            // Fallback to original url
        }
    }
    
    if (!url.startsWith('/') && !url.startsWith('http')) {
        return '/' + url;
    }
    
    return url;
};

export const downloadFile = async (url, customFileName) => {
    if (!url) return;
    const fileUrl = getFileUrl(url);
    const fileName = customFileName || getFileName(url);

    try {
        const response = await fetch(fileUrl, {
            method: 'GET',
            headers: {
                'Accept': '*/*',
            },
        });

        if (!response.ok) {
            throw new Error(`Server returned HTTP ${response.status}`);
        }

        const blob = await response.blob();
        const blobUrl = window.URL.createObjectURL(blob);
        
        const link = document.createElement('a');
        link.href = blobUrl;
        link.download = fileName;
        document.body.appendChild(link);
        link.click();
        
        document.body.removeChild(link);
        window.URL.revokeObjectURL(blobUrl);
    } catch (error) {
        console.warn('Direct blob fetch failed, triggering fallback download:', error);
        // Fallback: create invisible anchor and trigger browser download
        const fallbackLink = document.createElement('a');
        fallbackLink.href = fileUrl;
        fallbackLink.target = '_blank';
        fallbackLink.download = fileName;
        document.body.appendChild(fallbackLink);
        fallbackLink.click();
        document.body.removeChild(fallbackLink);
    }
};
