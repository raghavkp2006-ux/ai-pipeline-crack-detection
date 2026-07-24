import axios from 'axios';
import { CONFIG } from '../config';

export interface DefectResult {
  label: string;
  confidence_pct: number;
  bbox_pixels: number[];
  physical_size_cm: {
    width: number;
    height: number;
  };
}

export interface PredictionResponse {
  defects: DefectResult[];
}

const api = axios.create({
  baseURL: CONFIG.BASE_URL,
  timeout: 30000, // 30 seconds timeout for image processing
});

export const uploadImage = async (imageUri: string): Promise<PredictionResponse> => {
  try {
    const formData = new FormData();
    
    // Extract filename and type from URI
    const filename = imageUri.split('/').pop() || 'upload.jpg';
    const match = /\.(\w+)$/.exec(filename);
    const type = match ? `image/${match[1]}` : `image/jpeg`;

    formData.append('file', {
      uri: imageUri,
      name: filename,
      type,
    } as any);

    const response = await api.post<PredictionResponse>('/predict', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });

    return response.data;
  } catch (error: any) {
    console.error("API Upload Error:", error.message);
    if (error.response) {
      throw new Error(`Server Error: ${error.response.status}`);
    } else if (error.request) {
      throw new Error("Network Error: Could not reach the backend. Check your IP and network connection.");
    } else {
      throw new Error(`Error: ${error.message}`);
    }
  }
};
