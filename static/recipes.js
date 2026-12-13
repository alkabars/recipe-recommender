"use strict";
const results = document.getElementById("results");
const message = document.getElementById("message");
const count = document.getElementById("count");
const next = document.getElementById("next-page");
async function post(path, fields) {
  const response = await fetch(path, {method: "POST", body: new URLSearchParams(fields)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.message || "Request failed.");
  return data;
}
function card(recipe) {
  const article = document.createElement("article");
  article.className = "recipe";
  const heading = document.createElement("h3");
  heading.textContent = recipe.title || "Untitled recipe";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "summary-button";
  button.dataset.id = String(recipe.id);
  button.textContent = "Show summary";
  const summary = document.createElement("p");
  summary.className = "recipe-summary";
  summary.setAttribute("role", "status");
  summary.hidden = true;
  article.append(heading, button, summary);
  return article;
}
results.addEventListener("click", async event => {
  const button = event.target.closest(".summary-button");
  if (!button || button.disabled) return;
  const summary = button.parentElement.querySelector(".recipe-summary");
  if (!summary.hidden) {
    summary.hidden = true;
    button.textContent = "Show summary";
    return;
  }
  button.disabled = true;
  try {
    const data = await post("/get_recipe_summary", {recipe_id: button.dataset.id});
    const parsed = new DOMParser().parseFromString(data.recipe_summary, "text/html");
    summary.textContent = parsed.body.textContent;
    summary.hidden = false;
    button.textContent = "Hide summary";
  } catch (error) {
    message.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
if (next) next.addEventListener("click", async () => {
  next.disabled = true;
  message.textContent = "";
  try {
    const data = await post("/get_recipes", {url: next.dataset.url});
    data.data.forEach(recipe => results.append(card(recipe)));
    count.textContent = "Showing " + data.paginateData.showing_total + " of " + data.paginateData.total + " matches.";
    if (data.paginateData.next_page) next.dataset.url = data.paginateData.next_page;
    else next.hidden = true;
  } catch (error) {
    message.textContent = error.message;
  } finally {
    next.disabled = false;
  }
});
