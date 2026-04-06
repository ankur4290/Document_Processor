import axios from 'axios';

const API_URL = 'http://localhost:8000';

export const uploadDocument = async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const res = await axios.post(`${API_URL}/upload/`, formData);
    return res.data;
};

export const fetchDocuments = async (search?: string, status?: string) => {
    let url = `${API_URL}/documents/`;
    const params = new URLSearchParams();
    if (search) params.append('search', search);
    if (status && status !== 'All') params.append('status', status);
    if (params.toString()) {
        url += `?${params.toString()}`;
    }
    const res = await axios.get(url);
    return res.data;
};

export const fetchDocument = async (id: number) => {
    const res = await axios.get(`${API_URL}/documents/${id}`);
    return res.data;
};

export const updateDocument = async (id: number, data: any) => {
    const res = await axios.put(`${API_URL}/documents/${id}`, data);
    return res.data;
};

export const retryDocument = async (id: number) => {
    const res = await axios.post(`${API_URL}/documents/${id}/retry`);
    return res.data;
};
