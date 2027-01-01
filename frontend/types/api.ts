// Names for the generated schema. Run `npm run types` after changing the API.
import type { components } from "./schema";

type Schemas = components["schemas"];

export type Brand = Schemas["BrandCount"];
export type Cart = Schemas["Cart"];
export type CartLine = Schemas["CartLine"];
export type CatalogueInfo = Schemas["CatalogueInfo"];
export type Category = Schemas["Category"];
export type ChatResponse = Omit<Schemas["ChatResponse"], "state"> & { state: ShoppingState };
export type CheckoutPreview = Schemas["CheckoutPreview"];
export type CompareResponse = Schemas["CompareResponse"];
export type Facet = Schemas["Facet"];
export type FilterOptions = Schemas["FilterOptions"];
export type FilterStep = Schemas["FilterStepItem"];
export type GroundedAnswer = Schemas["GroundedAnswer"];
export type ProductCard = Schemas["ProductCard"];
export type ProductDetail = Schemas["ProductDetail"];
export type ProductPage = Schemas["ProductPage"];
export type RecommendedProduct = Schemas["RecommendedProduct"];
export type SearchResponse = Omit<Schemas["SearchResponse"], "state"> & { state: ShoppingState };

// The API fills in every default, so a state it returns has no missing fields.
type Complete<T> = { [K in keyof T]-?: Exclude<T[K], undefined> };
export type Constraints = Complete<Schemas["Constraints"]>;
export type ShoppingState = Omit<Complete<Schemas["ShoppingState"]>, "constraints"> & { constraints: Constraints };
export type SpecValue = Schemas["SpecValue"];
export type SortBy = ShoppingState["sort_by"];
