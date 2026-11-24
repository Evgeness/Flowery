import { useState, useEffect } from 'react';
import { Box, Typography, Paper, TextField, Button, Alert } from '@mui/material';
import { Send } from '@mui/icons-material'; // <-- Добавили иконку
import api from '../shared/api/axios';

export default function Profile() {
  const [email, setEmail] = useState('');
  
  // Состояния для смены пароля
  const [oldPass, setOldPass] = useState('');
  const [newPass, setNewPass] = useState('');
  
  // Состояния для смены email
  const [newEmail, setNewEmail] = useState('');
  const [emailPassword, setEmailPassword] = useState('');
  
  // Состояния для проверки почты
  const [testingEmail, setTestingEmail] = useState(false);
  const [testMsg, setTestMsg] = useState<{text: string, type: 'success'|'error'} | null>(null);

  const [msg, setMsg] = useState<{text: string, type: 'success'|'error'} | null>(null);

  useEffect(() => {
    api.get('/auth/me').then(res => setEmail(res.data.email));
  }, []);

  // --- ЛОГИКА ПРОВЕРКИ ПОЧТЫ ---
  const handleTestEmail = async () => {
    setTestingEmail(true);
    setTestMsg(null);
    try {
      await api.post('/auth/test-email');
      setTestMsg({ text: "Письмо отправлено! Проверьте почту (и Спам).", type: 'success' });
      setTimeout(() => setTestMsg(null), 4000);
    } catch (e) { 
      setTestMsg({ text: "Ошибка отправки. Попробуйте позже.", type: 'error' }); 
      setTimeout(() => setTestMsg(null), 4000);
    } finally { 
      setTestingEmail(false); 
    }
  };

  // Обработчик смены пароля
  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPass.length < 6) {
      setMsg({text: 'Новый пароль должен быть не менее 6 символов', type: 'error'});
      setTimeout(() => setMsg(null), 4000);
      return;
    }
    try {
      await api.post('/auth/change-password', { old_password: oldPass, new_password: newPass });
      setMsg({text: 'Пароль изменен!', type: 'success'});
      setOldPass(''); setNewPass('');
      setTimeout(() => setMsg(null), 3000);
    } catch (e: any) { 
      setMsg({text: e.response?.data?.detail || 'Ошибка', type: 'error'}); 
      setTimeout(() => setMsg(null), 3000);
    }
  };

  // Обработчик смены email
  const handleChangeEmail = async (e: React.FormEvent) => {
    e.preventDefault();
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(newEmail)) {
      setMsg({text: 'Некорректный формат email', type: 'error'});
      setTimeout(() => setMsg(null), 4000);
      return;
    }

    try {
      await api.post('/auth/change-email', { new_email: newEmail, password: emailPassword });
      setMsg({text: 'Email успешно изменен!', type: 'success'});
      setEmail(newEmail); // Обновляем отображение на странице
      setNewEmail(''); setEmailPassword('');
      setTimeout(() => setMsg(null), 4000);
    } catch (e: any) { 
      setMsg({text: e.response?.data?.detail || 'Ошибка смены email', type: 'error'}); 
      setTimeout(() => setMsg(null), 4000);
    }
  };

  return (
    <Box sx={{ maxWidth: 600, mx: 'auto' }}>
      <Typography variant="h4" sx={{ mb: 3, fontWeight: 600, color: '#1b5e20' }}>Профиль</Typography>
      
      {/* Уведомления для форм (пароль, email) */}
      {msg && <Alert severity={msg.type} sx={{ mb: 2 }}>{msg.text}</Alert>}

      {/* Блок с текущим email и проверкой */}
      <Paper sx={{ p: 3, mb: 3, borderRadius: 3 }}>
        <Typography variant="h6" sx={{ mb: 1 }}>Текущий Email: {email}</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          📧 Уведомления о поливе всегда включены и будут приходить на этот адрес.
        </Typography>
        
        {/* Кнопка проверки почты */}
        <Button 
          size="small" 
          startIcon={<Send />} 
          onClick={handleTestEmail} 
          disabled={testingEmail} 
          variant="outlined"
        >
          {testingEmail ? 'Отправка...' : 'Проверить почту'}
        </Button>

        {/* Сообщение о результате проверки */}
        {testMsg && <Alert severity={testMsg.type} sx={{ mt: 2 }}>{testMsg.text}</Alert>}
      </Paper>

      {/* Блок смены Email */}
      <Paper sx={{ p: 3, mb: 3, borderRadius: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>Изменить Email</Typography>
        <form onSubmit={handleChangeEmail}>
          <TextField label="Новый Email" type="email" fullWidth sx={{ mb: 2 }} value={newEmail} onChange={e => setNewEmail(e.target.value)} required />
          <TextField label="Введите пароль для подтверждения" type="password" fullWidth sx={{ mb: 2 }} value={emailPassword} onChange={e => setEmailPassword(e.target.value)} required />
          <Button type="submit" variant="contained" color="primary">Сохранить новый Email</Button>
        </form>
      </Paper>

      {/* Блок смены пароля */}
      <Paper sx={{ p: 3, borderRadius: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>Смена пароля</Typography>
        <form onSubmit={handleChangePassword}>
          <TextField label="Старый пароль" type="password" fullWidth sx={{ mb: 2 }} value={oldPass} onChange={e => setOldPass(e.target.value)} required />
          <TextField label="Новый пароль" type="password" fullWidth sx={{ mb: 2 }} value={newPass} onChange={e => setNewPass(e.target.value)} required />
          <Button type="submit" variant="contained">Сменить пароль</Button>
        </form>
      </Paper>
    </Box>
  );
}