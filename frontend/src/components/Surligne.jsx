/** Texte dont les mots recherchés sont surlignés : [[morceau, trouvé ?], …], préparé par l'API. */
export default function Surligne({ morceaux }) {
  return morceaux.map(([texte, trouve], i) => (trouve ? <mark key={i}>{texte}</mark> : texte));
}
