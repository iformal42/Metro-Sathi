// Shrink phone photos before upload. A 12 MP photo is ~4 MB; at 1024 px JPEG
// it is ~150 KB, which uploads fast on mobile data and is plenty for Gemini
// to read a station sign.

const MAX_SIDE = 1024;
const JPEG_QUALITY = 0.8;

/** Load a File into something drawable on a canvas. */
async function loadBitmap(file) {
  if ('createImageBitmap' in window) {
    // imageOrientation keeps portrait phone photos upright.
    return createImageBitmap(file, { imageOrientation: 'from-image' });
  }
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      URL.revokeObjectURL(url);
      resolve(img);
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('Could not open that photo.'));
    };
    img.src = url;
  });
}

/**
 * Compress an image File to JPEG (max 1024 px on the longest side).
 * @returns {Promise<{base64: string, mime: string, previewUrl: string}>}
 *   base64 has no "data:" prefix; previewUrl is a data URL for <img>.
 */
export async function compressImage(file) {
  const bitmap = await loadBitmap(file);
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const width = Math.round(bitmap.width * scale);
  const height = Math.round(bitmap.height * scale);

  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  canvas.getContext('2d').drawImage(bitmap, 0, 0, width, height);
  bitmap.close?.();

  const previewUrl = canvas.toDataURL('image/jpeg', JPEG_QUALITY);
  return {
    base64: previewUrl.split(',')[1],
    mime: 'image/jpeg',
    previewUrl,
  };
}
