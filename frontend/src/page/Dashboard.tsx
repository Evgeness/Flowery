import { useEffect, useState } from 'react';
import { Box, Typography, Button, Card, CardContent, Alert, Fade, CircularProgress } from '@mui/material';
import { LocalFlorist, Spa, Warning } from '@mui/icons-material'; 
import { Link, useNavigate } from 'react-router-dom';
import api from '../shared/api/axios';

interface UserPlant {
  id: number;
  custom_name: string | null;
  last_watered_at: string;
  next_watering_at: string;
  plant: { id: number; name: string; description: string; watering_interval_days: number; };
}

export default function Dashboard() {
  const navigate = useNavigate();
  const [plants, setPlants] = useState<UserPlant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        const response = await api.get('/my-plants');
        setPlants(response.data);
      } catch (err: any) {
        if (err.response?.status === 401) navigate('/login');
        else setError('Не удалось загрузить данные.');
      } finally { setLoading(false); }
    };
    fetchData();
  }, [navigate]);

  const handleWater = async (id: number) => {
    try {
      await api.post(`/my-plants/${id}/water`);
      const response = await api.get('/my-plants');
      setPlants(response.data);
    } catch (err) { alert("Ошибка при поливе"); }
  };

  if (loading) return <Box sx={{ display: 'flex', justifyContent: 'center', mt: 10 }}><CircularProgress size={60} sx={{ color: '#56ab2f' }} /></Box>;
  if (error) return <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>;

  return (
    <Box>
      {/* Заголовок страницы */}
      <Box sx={{ mb: 4 }}>
        <Fade in={true} timeout={500}>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 600, color: '#1b5e20' }}>
            {plants.length === 0 ? 'Добро пожаловать!' : 'Мои растения'}
          </Typography>
        </Fade>
      </Box>

      {/* Список растений */}
      {plants.length === 0 ? (
        <Fade in={true} timeout={800}>
          <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '60vh', textAlign: 'center' }}>
            <Typography variant="h5" gutterBottom sx={{ fontWeight: 600, color: '#1b5e20' }}>Выберите свое первое растение</Typography>
            <Button variant="contained" startIcon={<LocalFlorist />} onClick={() => navigate('/select-plant')} sx={{ mt: 2, borderRadius: 50, px: 4, py: 1.5, background: 'linear-gradient(45deg, #69ee51 30%, #44ac2af1 90%)', color: '#fff', fontWeight: 'bold' }}>Добавьте растение</Button>
          </Box>
        </Fade>
      ) : (
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: '1fr 1fr 1fr' }, gap: 3 }}>
          {plants.map((item, index) => {
            const isOverdue = new Date(item.next_watering_at) < new Date();

            return (
              <Card 
                key={item.id} 
                sx={{ 
                  p: 2, borderRadius: 3, display: 'flex', flexDirection: 'column', height: '100%',
                  opacity: 0, animation: 'slideUp 0.5s ease-out forwards', animationDelay: `${index * 0.1}s`,
                  '@keyframes slideUp': { '0%': { opacity: 0, transform: 'translateY(20px)' }, '100%': { opacity: 1, transform: 'translateY(0)' } },
                  border: isOverdue ? '2px solid #f44336' : 'none',
                  bgcolor: isOverdue ? '#fff8f8' : '#fff'
                }}
              >
                <CardContent sx={{ flexGrow: 1 }}>
                  <Typography variant="h6" component="h3" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
                    {item.custom_name || item.plant.name}
                    {isOverdue && <Warning color="error" fontSize="small" />}
                  </Typography>
                  <Typography variant="body2" sx={{ mt: 1, color: isOverdue ? '#d32f2f' : 'text.secondary', fontWeight: isOverdue ? 'bold' : 'normal' }}>
                    {isOverdue ? '⚠️ Пора полить!' : `Следующий полив: ${new Date(item.next_watering_at).toLocaleDateString('ru-RU')}`}
                  </Typography>
                </CardContent>
                
                <Box sx={{ display: 'flex', gap: 1, p: 2, pt: 0 }}>
                  <Button component={Link} to={`/plant/${item.id}`} variant="contained" startIcon={<Spa />} sx={{ flexGrow: 1, background: 'linear-gradient(45deg, #56ab2f 0%, #a8e063 100%)', color: '#fff', fontWeight: 'bold' }}>Подробнее</Button>
                  <Button variant="outlined" onClick={() => handleWater(item.id)} title="Полить" sx={{ borderColor: '#56ab2f', color: '#56ab2f' }}>💧</Button>
                </Box>
              </Card>
            );
          })}
        </Box>
      )}
    </Box>
  );
}