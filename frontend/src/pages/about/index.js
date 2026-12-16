import { Container, Main } from '../../components'
import styles from './styles.module.css'
import MetaTags from 'react-meta-tags'

const About = () => {

  return <Main>
    <MetaTags>
      <title>О проекте</title>
      <meta name="description" content="Фудграм — рецепты, любимые авторы и удобный список покупок." />
      <meta property="og:title" content="Фудграм — О проекте" />
    </MetaTags>
    
    <Container>
      <h1 className={styles.title}>О проекте</h1>
      <div className={styles.content}>
        <div>
          <h2 className={styles.subtitle}>Готовьте и делитесь рецептами</h2>
          <div className={styles.text}>
            <p className={styles.textItem}>
              Фудграм — место для ваших любимых рецептов. Публикуйте свои блюда,
              находите новые идеи и подписывайтесь на авторов, чьи рецепты хочется повторить.
            </p>
            <p className={styles.textItem}>
              Сохраняйте понравившиеся рецепты в избранное, а блюда, которые собираетесь
              приготовить, добавляйте в список покупок. Фудграм объединит одинаковые
              ингредиенты, сложит их количество и подготовит список для скачивания.
            </p>
            <p className={styles.textItem}>
              Читать рецепты можно без регистрации. Создайте аккаунт, чтобы публиковать
              свои рецепты, подписываться на авторов и пользоваться списком покупок.
            </p>
            <p className={styles.textItem}>
              Проект выполнен в рамках обучения в Яндекс Практикуме. Я разработал бэкенд,
              написал тесты и настроил развёртывание и автоматическое обновление сайта.
            </p>
          </div>
        </div>
        <aside>
          <h2 className={styles.additionalTitle}>
            Ссылки
          </h2>
          <div className={styles.text}>
            <p className={styles.textItem}>
              Репозиторий: <a href="https://github.com/VyacheslavPetrukovich/foodgram" className={styles.textLink}>GitHub</a>
            </p>
            <p className={styles.textItem}>
              Автор проекта: <a href="https://github.com/VyacheslavPetrukovich" className={styles.textLink}>Vyacheslav Petrukovich</a>
            </p>
            <p className={styles.textItem}>
              Другие мои проекты: <a href="https://kittygram.prohomework.ru/" className={styles.textLink}>Kittygram</a>
              {' и '}
              <a href="https://blogicum.prohomework.ru/" className={styles.textLink}>Blogicum</a>
            </p>
          </div>
        </aside>
      </div>
      
    </Container>
  </Main>
}

export default About

