/**
 * Trigger a browser download for a Blob API response, extracting filename from Content-Disposition.
 */
export const downloadBlobResponse = (response, defaultFilename) => {
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;

    const contentDisposition = response.headers?.['content-disposition'];
    let filename = defaultFilename;
    if (contentDisposition) {
        const matches = /filename="([^"]+)"/.exec(contentDisposition);
        if (matches?.[1]) {
            filename = matches[1];
        }
    }

    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.parentNode?.removeChild(link);
    window.URL.revokeObjectURL(url);
};
