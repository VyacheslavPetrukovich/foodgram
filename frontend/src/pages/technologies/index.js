import { Container, Main } from '../../components'
import styles from './styles.module.css'
import MetaTags from 'react-meta-tags'

const Technologies = () => {

  return <Main>
    <MetaTags>
      <title>Технологии</title>
      <meta name="description" content="Технологии Фудграма: Python, Django, React, PostgreSQL и Docker." />
      <meta property="og:title" content="Фудграм — Технологии" />
    </MetaTags>
    
    <Container>
      <h1 className={styles.title}>Технологии</h1>
      <div className={styles.content}>
        <div>
          <h2 className={styles.subtitle}>На чём работает Фудграм</h2>
          <div className={styles.text}>
            <ul className={styles.textItem}>
              <li className={styles.textItem}>
                Python 3.12 — язык программирования бэкенда.
              </li>
              <li className={styles.textItem}>
                Django — модели данных, работа с базой и панель администратора.
              </li>
              <li className={styles.textItem}>
                Django REST Framework — API, проверка данных и права доступа.
              </li>
              <li className={styles.textItem}>
                Djoser — регистрация пользователей и авторизация по токену.
              </li>
              <li className={styles.textItem}>
                PostgreSQL 17 — хранение пользователей, рецептов и их связей.
              </li>
              <li className={styles.textItem}>
                React — интерфейс приложения.
              </li>
              <li className={styles.textItem}>
                Gunicorn — запуск Django и обработка запросов на сервере.
              </li>
              <li className={styles.textItem}>
                Nginx — приём HTTPS-запросов, передача запросов бэкенду и отдача файлов.
              </li>
              <li className={styles.textItem}>
                Docker и Docker Compose — сборка и запуск приложения в контейнерах.
              </li>
              <li className={styles.textItem}>
                GitHub Actions — проверка стиля, запуск тестов, сборка образа и деплой.
              </li>
            </ul>
          </div>
        </div>
      </div>
      
    </Container>
  </Main>
}

export default Technologies

